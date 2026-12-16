"""Config flow for Gestagua Bluesphere."""
from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers import selector

from .api import Contract, GestaguaAuthError, GestaguaClient, GestaguaError
from .const import (
    CONF_BACKFILL_DAYS,
    CONF_CONTRACT,
    CONF_LEAK_THRESHOLD,
    DEFAULT_BACKFILL_DAYS,
    DEFAULT_LEAK_THRESHOLD,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)

USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_USERNAME): str,
        vol.Required(CONF_PASSWORD): selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
        ),
        vol.Required(CONF_BACKFILL_DAYS, default=DEFAULT_BACKFILL_DAYS): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=1095)
        ),
    }
)


def _contract_data(contract: Contract) -> dict[str, Any]:
    return {"number": contract.number, "address": contract.address, "ids": contract.ids}


class GestaguaConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow."""

    VERSION = 1

    def __init__(self) -> None:
        self._user_input: dict[str, Any] = {}
        self._contracts: dict[str, Contract] = {}

    async def _async_login(self, username: str, password: str) -> tuple[GestaguaClient, list[Contract]]:
        client = GestaguaClient(async_get_clientsession(self.hass), username, password)
        await client.login()
        return client, await client.async_get_contracts()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                client, contracts = await self._async_login(user_input[CONF_USERNAME], user_input[CONF_PASSWORD])
                telereading = [c for c in contracts if await client.async_has_telereading(c)]
            except GestaguaAuthError as err:
                errors["base"] = "otp_not_supported" if "OTP" in str(err) else "invalid_auth"
            except GestaguaError:
                _LOGGER.exception("Error connecting to Gestagua")
                errors["base"] = "cannot_connect"
            else:
                if not contracts:
                    return self.async_abort(reason="no_contracts")
                if not telereading:
                    return self.async_abort(reason="no_telereading")
                self._user_input = user_input
                self._contracts = {str(c.number): c for c in telereading}
                if len(telereading) == 1:
                    return await self._async_create(telereading[0])
                return await self.async_step_contract()

        return self.async_show_form(step_id="user", data_schema=USER_SCHEMA, errors=errors)

    async def async_step_contract(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return await self._async_create(self._contracts[user_input[CONF_CONTRACT]])
        options = [
            selector.SelectOptionDict(value=key, label=f"{key} · {c.address}".strip(" ·"))
            for key, c in self._contracts.items()
        ]
        return self.async_show_form(
            step_id="contract",
            data_schema=vol.Schema({vol.Required(CONF_CONTRACT): selector.SelectSelector(selector.SelectSelectorConfig(options=options))}),
        )

    async def _async_create(self, contract: Contract) -> ConfigFlowResult:
        await self.async_set_unique_id(str(contract.number))
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=f"Gestagua {contract.number}",
            data={
                CONF_USERNAME: self._user_input[CONF_USERNAME].strip().upper(),
                CONF_PASSWORD: self._user_input[CONF_PASSWORD],
                CONF_BACKFILL_DAYS: self._user_input[CONF_BACKFILL_DAYS],
                CONF_CONTRACT: _contract_data(contract),
            },
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            try:
                await self._async_login(entry.data[CONF_USERNAME], user_input[CONF_PASSWORD])
            except GestaguaAuthError:
                errors["base"] = "invalid_auth"
            except GestaguaError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(entry, data_updates={CONF_PASSWORD: user_input[CONF_PASSWORD]})
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {vol.Required(CONF_PASSWORD): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD))}
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry) -> OptionsFlow:
        return GestaguaOptionsFlow()


class GestaguaOptionsFlow(OptionsFlow):
    """Options: leak threshold."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        current = self.config_entry.options.get(CONF_LEAK_THRESHOLD, DEFAULT_LEAK_THRESHOLD)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_LEAK_THRESHOLD, default=current): selector.NumberSelector(
                        selector.NumberSelectorConfig(min=0.5, max=100, step=0.5, unit_of_measurement="L/h", mode=selector.NumberSelectorMode.BOX)
                    )
                }
            ),
        )
