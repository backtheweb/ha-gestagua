"""Minimal async client for the Gestagua Bluesphere (SmartCloud) public API.

The same API is used by the official web app at https://bluesphereov.gestagua.es.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import aiohttp

_LOGGER = logging.getLogger(__name__)

BASE_URL = "https://smartcloud.gestagua.es/SmartCloudRest.svc/rest/postCall/PUBLIC/{method}/"
TIMEOUT = aiohttp.ClientTimeout(total=60)

# Error messages the API returns in "ErrorMsg" that mean the credentials or the session are not valid.
AUTH_ERRORS = {
    "Incorrect username or password",
    "OTPNeeded",
    "InvalidOTP",
    "MaximoIntentosLogin",
    "AbonadoInactivo",
    "AbonadoBloqueado",
    "ContrasenaCaducada",
    "Incorrect Sesion",
}

# Only the contract fields the API needs to identify a contract. Personal data (IBAN, names...) is never kept.
CONTRACT_KEYS = ("ClaseCon", "Contrato", "Nivel0", "Nivel1G", "Nivel2G", "Nivel3G", "SistemaG", "PuntoSum")

# RatioDeMuestreo values used by the web app.
RATIO_HOURLY = 0
RATIO_DAILY = 1
RATIO_MONTHLY = 2


class GestaguaError(Exception):
    """Generic API error."""


class GestaguaAuthError(GestaguaError):
    """Invalid credentials or session."""


@dataclass(frozen=True)
class Contract:
    """A water supply contract."""

    number: int
    address: str
    ids: dict[str, Any]

    @property
    def id_contrato(self) -> dict[str, Any]:
        """Contract identifier object expected by most endpoints."""
        return {k: self.ids.get(k) for k in ("ClaseCon", "Contrato", "Nivel2G", "Nivel3G", "SistemaG", "Nivel1G", "Nivel0")}


@dataclass(frozen=True)
class SupplyType:
    """Supply type of a contract and its meter."""

    code: int
    name: str | None
    meter_number: str | None


@dataclass(frozen=True)
class Reading:
    """One telereading: volume consumed (m³) in the period that starts at `start`."""

    start: datetime
    volume_m3: float


# Manufacturer alarm code for a leak (Aimei / Adimetering UWM meters).
ALARM_CODE_LEAK = 2208


@dataclass(frozen=True)
class MeterAlarm:
    """An alarm raised by the meter. `end` is None while it is still active."""

    code: int
    description: str
    start: datetime
    end: datetime | None

    @property
    def active(self) -> bool:
        return self.end is None

    @property
    def is_leak(self) -> bool:
        return self.code == ALARM_CODE_LEAK


class GestaguaClient:
    """Async client. Logs in lazily and logs in again once if the session expires."""

    def __init__(self, session: aiohttp.ClientSession, username: str, password: str) -> None:
        self._session = session
        self._username = username.strip().upper()
        self._password = password
        self._token: str | None = None

    async def _post(self, method: str, body: dict[str, Any]) -> Any:
        url = BASE_URL.format(method=method)
        try:
            async with self._session.post(
                url,
                json=body,
                headers={"Content-Type": "application/json;charset=utf-8"},
                timeout=TIMEOUT,
            ) as resp:
                text = await resp.text()
                status = resp.status
        except (aiohttp.ClientError, TimeoutError) as err:
            raise GestaguaError(f"Network error calling {method}: {err}") from err

        data: Any = None
        if text:
            try:
                data = json.loads(text)
            except ValueError:
                data = text
        if status == 401:
            raise GestaguaAuthError(f"Session not valid ({method})")
        if status != 200:
            raise GestaguaError(f"HTTP {status} calling {method}")
        if isinstance(data, dict):
            error = data.get("ErrorMsg")
            if isinstance(error, str) and error:
                if error in AUTH_ERRORS:
                    raise GestaguaAuthError(error)
                raise GestaguaError(f"{method}: {error}")
        return data

    async def login(self) -> None:
        """Log in and keep the session token."""
        data = await self._post(
            "ov_loginOTP",
            {"login": {"username": self._username, "password": self._password, "otpCode": None}},
        )
        token = data if isinstance(data, str) else (data or {}).get("token") or (data or {}).get("Token")
        if not isinstance(token, str) or len(token) < 4:
            raise GestaguaAuthError("Login failed: no token in response")
        self._token = token

    async def _call(self, method: str, body: dict[str, Any]) -> Any:
        if self._token is None:
            await self.login()
        try:
            return await self._post(method, {"token": self._token, **body})
        except GestaguaAuthError:
            # The session may have expired: log in again once and retry.
            self._token = None
            await self.login()
            return await self._post(method, {"token": self._token, **body})

    async def async_get_contracts(self) -> list[Contract]:
        """Contracts of the logged-in holder."""
        data = await self._call("ov_getContratosDelTitular", {})
        items = data if isinstance(data, list) else (data or {}).get("contratos", [])
        contracts = [
            Contract(
                number=int(item["Contrato"]),
                address=str(item.get("DenDomSuministro") or ""),
                ids={k: item.get(k) for k in CONTRACT_KEYS},
            )
            for item in items
            if item.get("Contrato") is not None
        ]
        return sorted(contracts, key=lambda c: c.number)

    async def async_has_telereading(self, contract: Contract) -> bool:
        """Whether the contract's meter sends telereadings."""
        return await self._call("ov_esContadorConTelelectura", {"contrato": contract.ids}) is True

    async def async_get_supply_type(self, contract: Contract) -> SupplyType:
        """Supply type (needed to query telereadings) and meter number."""
        data = await self._call("ov_obtenerTiposDeSuministroDeContrato", {"idContrato": contract.id_contrato})
        if not isinstance(data, list) or not data:
            raise GestaguaError("Contract has no supply type")
        first = data[0]
        return SupplyType(
            code=int(first["TipoSum"]),
            name=first.get("DenTipoSum"),
            meter_number=str(first["NumConta"]) if first.get("NumConta") else None,
        )

    async def async_get_readings(
        self,
        contract: Contract,
        supply_type: SupplyType,
        start: datetime,
        end: datetime,
        utc_offset_hours: float,
        ratio: int = RATIO_HOURLY,
    ) -> list[Reading]:
        """Telereadings between start and end (both timezone-aware).

        Readings may be missing for some hours; the next reading then holds the volume of the gap.
        """
        data = await self._call(
            "ov_obtenerTelelecturasPorFiltro",
            {
                "filtro": {
                    "Contrato": contract.ids["Contrato"],
                    "Nivel3G": contract.ids["Nivel3G"],
                    "Nivel2G": contract.ids["Nivel2G"],
                    "Nivel1G": contract.ids["Nivel1G"],
                    "TipoDeSuministro": supply_type.code,
                    "PuntoDeSuministro": contract.ids["PuntoSum"],
                    "FechaDesde": int(start.timestamp() * 1000),
                    "FechaHasta": int(end.timestamp() * 1000),
                    "RatioDeMuestreo": ratio,
                },
                "UtcOffset": utc_offset_hours,
            },
        )
        readings: list[Reading] = []
        for item in data if isinstance(data, list) else []:
            ts = item.get("FechaPrimeraTelelectura") or item.get("FechaUltimaTelelectura") or item.get("Fecha")
            if not ts:
                continue
            readings.append(
                Reading(
                    start=datetime.fromtimestamp(int(ts) / 1000, tz=timezone.utc),
                    volume_m3=max(float(item.get("Consumo") or 0), 0.0),
                )
            )
        return sorted(readings, key=lambda r: r.start)

    async def async_get_alarms(self, contract: Contract) -> list[dict[str, Any]]:
        """Telereading alarms reported for the contract."""
        data = await self._call("ov_getAlarmasTelelectura", {"idContrato": contract.id_contrato})
        return data if isinstance(data, list) else []

    async def async_get_meter_alarms(
        self, contract: Contract, start: datetime | None = None, end: datetime | None = None
    ) -> list[MeterAlarm]:
        """Alarms raised by the meter itself (leak, empty pipe, low temperature...)."""
        data = await self._call(
            "ov_getAlarmasFabricante",
            {
                "idContrato": contract.id_contrato,
                "fechaDesde": int(start.timestamp() * 1000) if start else None,
                "fechaHasta": int(end.timestamp() * 1000) if end else None,
            },
        )
        alarms: list[MeterAlarm] = []
        for item in data if isinstance(data, list) else []:
            if not item.get("FechaInicio"):
                continue
            alarms.append(
                MeterAlarm(
                    code=int(item.get("Codigo") or 0),
                    description=str(item.get("Descripcion") or ""),
                    start=datetime.fromtimestamp(int(item["FechaInicio"]) / 1000, tz=timezone.utc),
                    end=datetime.fromtimestamp(int(item["FechaFin"]) / 1000, tz=timezone.utc) if item.get("FechaFin") else None,
                )
            )
        return sorted(alarms, key=lambda a: a.start, reverse=True)
