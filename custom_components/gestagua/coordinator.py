"""Data update coordinator: imports hourly telereadings into long-term statistics."""
from __future__ import annotations

import logging
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.models import StatisticData, StatisticMetaData
from homeassistant.components.recorder.statistics import (
    async_add_external_statistics,
    get_last_statistics,
    statistics_during_period,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfVolume
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import Contract, GestaguaAuthError, GestaguaClient, GestaguaError, MeterAlarm, Reading, SupplyType
from .const import CHUNK_DAYS, DOMAIN, REFETCH_HOURS, UPDATE_INTERVAL

try:  # HA >= 2025.2
    from homeassistant.components.recorder.models import StatisticMeanType
except ImportError:  # pragma: no cover
    StatisticMeanType = None  # type: ignore[assignment]

_LOGGER = logging.getLogger(__name__)

NIGHT_START_HOUR = 0
NIGHT_END_HOUR = 6


@dataclass
class DaySummary:
    """Consumption summary of one local day, in litres."""

    day: date
    total_l: float
    night_l: float
    min_hour_l: float | None
    hours_with_data: int


@dataclass
class GestaguaData:
    """What the sensors show."""

    supply_type: SupplyType
    last_reading: datetime | None = None
    yesterday: DaySummary | None = None
    last_7_days_l: float | None = None
    alarms: list[dict[str, Any]] = field(default_factory=list)
    meter_alarms: list[MeterAlarm] = field(default_factory=list)

    @property
    def active_meter_alarms(self) -> list[MeterAlarm]:
        return [a for a in self.meter_alarms if a.active]

    @property
    def leak_alarm(self) -> MeterAlarm | None:
        return next((a for a in self.active_meter_alarms if a.is_leak), None)


def statistic_id_for(contract: Contract) -> str:
    """External statistic id for a contract (valid: lowercase, domain:object_id)."""
    return f"{DOMAIN}:water_{contract.number}"


class GestaguaCoordinator(DataUpdateCoordinator[GestaguaData]):
    """Fetches telereadings, imports them as hourly statistics and summarises them."""

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        client: GestaguaClient,
        contract: Contract,
        backfill_days: int,
    ) -> None:
        super().__init__(hass, _LOGGER, name=f"{DOMAIN}_{contract.number}", update_interval=UPDATE_INTERVAL, config_entry=entry)
        self.client = client
        self.contract = contract
        self.backfill_days = backfill_days
        self.statistic_id = statistic_id_for(contract)
        self._supply_type: SupplyType | None = None

    async def _async_update_data(self) -> GestaguaData:
        try:
            if self._supply_type is None:
                self._supply_type = await self.client.async_get_supply_type(self.contract)
            readings = await self._async_import_statistics()
            summary_readings = await self._async_recent_readings(readings)
            alarms = await self.client.async_get_alarms(self.contract)
            meter_alarms = await self.client.async_get_meter_alarms(
                self.contract, dt_util.now() - timedelta(days=90), dt_util.now()
            )
        except GestaguaAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except GestaguaError as err:
            raise UpdateFailed(str(err)) from err

        data = self._summarise(summary_readings, alarms)
        data.meter_alarms = meter_alarms
        return data

    # ------------------------------------------------------------------ helpers

    def _utc_offset_hours(self, when: datetime) -> float:
        offset = dt_util.as_local(when).utcoffset()
        return offset.total_seconds() / 3600 if offset else 0.0

    async def _async_fetch(self, start: datetime, end: datetime) -> list[Reading]:
        """Fetch hourly readings between start and end, in chunks."""
        assert self._supply_type is not None
        readings: list[Reading] = []
        chunk_start = start
        while chunk_start < end:
            chunk_end = min(chunk_start + timedelta(days=CHUNK_DAYS), end)
            readings.extend(
                await self.client.async_get_readings(
                    self.contract,
                    self._supply_type,
                    chunk_start,
                    chunk_end,
                    self._utc_offset_hours(chunk_start),
                )
            )
            chunk_start = chunk_end
        # Chunk edges can overlap by one reading.
        unique = {r.start: r for r in readings}
        return [unique[k] for k in sorted(unique)]

    async def _async_import_statistics(self) -> list[Reading]:
        """Import new (and recently corrected) hourly readings. Returns the readings fetched."""
        recorder = get_instance(self.hass)
        now = dt_util.now()

        last = await recorder.async_add_executor_job(
            get_last_statistics, self.hass, 1, self.statistic_id, True, {"sum"}
        )
        if last.get(self.statistic_id):
            last_start = dt_util.utc_from_timestamp(last[self.statistic_id][0]["start"])
            window_start = last_start - timedelta(hours=REFETCH_HOURS)
            # Running total just before the window, to keep the sum continuous.
            before = await recorder.async_add_executor_job(
                statistics_during_period,
                self.hass,
                window_start - timedelta(days=60),
                window_start,
                {self.statistic_id},
                "hour",
                None,
                {"sum"},
            )
            rows = before.get(self.statistic_id) or []
            base_sum = float(rows[-1]["sum"] or 0) if rows else 0.0
        else:
            window_start = dt_util.start_of_local_day(now - timedelta(days=self.backfill_days))
            base_sum = 0.0

        window_start = dt_util.as_utc(window_start).replace(minute=0, second=0, microsecond=0)
        readings = [r for r in await self._async_fetch(window_start, now) if r.start >= window_start]
        if not readings:
            return []

        hourly: dict[datetime, float] = defaultdict(float)
        for reading in readings:
            hourly[reading.start.replace(minute=0, second=0, microsecond=0)] += reading.volume_m3

        total = base_sum
        statistics: list[StatisticData] = []
        for hour in sorted(hourly):
            total += hourly[hour]
            statistics.append(StatisticData(start=hour, state=round(total, 4), sum=round(total, 4)))

        metadata: dict[str, Any] = {
            "has_sum": True,
            "name": f"Gestagua {self.contract.number}",
            "source": DOMAIN,
            "statistic_id": self.statistic_id,
            "unit_class": "volume",
            "unit_of_measurement": UnitOfVolume.CUBIC_METERS,
        }
        if StatisticMeanType is not None:
            metadata["mean_type"] = StatisticMeanType.NONE
        else:  # pragma: no cover
            metadata["has_mean"] = False

        async_add_external_statistics(self.hass, StatisticMetaData(**metadata), statistics)
        _LOGGER.debug("Imported %d hourly statistics for %s", len(statistics), self.statistic_id)
        return readings

    async def _async_recent_readings(self, fetched: list[Reading]) -> list[Reading]:
        """Readings of the last 8 local days, reusing what was just fetched when possible."""
        since = dt_util.as_utc(dt_util.start_of_local_day(dt_util.now() - timedelta(days=8)))
        if fetched and fetched[0].start <= since:
            return [r for r in fetched if r.start >= since]
        return await self._async_fetch(since, dt_util.now())

    def _summarise(self, readings: list[Reading], alarms: list[dict[str, Any]]) -> GestaguaData:
        assert self._supply_type is not None
        data = GestaguaData(supply_type=self._supply_type, alarms=alarms)
        if not readings:
            return data

        data.last_reading = readings[-1].start
        by_day: dict[date, list[tuple[int, float]]] = defaultdict(list)
        for reading in readings:
            local = dt_util.as_local(reading.start)
            by_day[local.date()].append((local.hour, reading.volume_m3 * 1000))

        today = dt_util.now().date()
        yesterday = today - timedelta(days=1)
        if yesterday in by_day:
            values = by_day[yesterday]
            data.yesterday = DaySummary(
                day=yesterday,
                total_l=round(sum(v for _, v in values), 1),
                night_l=round(sum(v for h, v in values if NIGHT_START_HOUR <= h < NIGHT_END_HOUR), 1),
                min_hour_l=round(min(v for _, v in values), 1),
                hours_with_data=len(values),
            )
        week = [today - timedelta(days=i) for i in range(1, 8)]
        if any(d in by_day for d in week):
            data.last_7_days_l = round(sum(v for d in week for _, v in by_day.get(d, [])), 1)
        return data
