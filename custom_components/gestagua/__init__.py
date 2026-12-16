"""Gestagua Bluesphere integration: smart water meter telereadings in Home Assistant."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import Contract, GestaguaClient
from .const import CONF_BACKFILL_DAYS, CONF_CONTRACT, DEFAULT_BACKFILL_DAYS
from .coordinator import GestaguaCoordinator

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BINARY_SENSOR]

type GestaguaConfigEntry = ConfigEntry[GestaguaCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: GestaguaConfigEntry) -> bool:
    """Set up a contract from a config entry."""
    client = GestaguaClient(async_get_clientsession(hass), entry.data[CONF_USERNAME], entry.data[CONF_PASSWORD])
    stored = entry.data[CONF_CONTRACT]
    contract = Contract(number=int(stored["number"]), address=stored.get("address", ""), ids=stored["ids"])
    coordinator = GestaguaCoordinator(
        hass,
        entry,
        client,
        contract,
        entry.data.get(CONF_BACKFILL_DAYS, DEFAULT_BACKFILL_DAYS),
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def _async_reload(hass: HomeAssistant, entry: GestaguaConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: GestaguaConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
