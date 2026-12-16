"""Possible leak: water kept flowing during every hour of yesterday."""
from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import GestaguaConfigEntry
from .const import CONF_LEAK_THRESHOLD, DEFAULT_LEAK_THRESHOLD
from .entity import GestaguaEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: GestaguaConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([GestaguaPossibleLeak(entry.runtime_data, entry.options.get(CONF_LEAK_THRESHOLD, DEFAULT_LEAK_THRESHOLD))])


class GestaguaPossibleLeak(GestaguaEntity, BinarySensorEntity):
    """On when the meter reports an active leak alarm, or no hour of yesterday was below the threshold."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator, threshold: float) -> None:
        super().__init__(coordinator, "possible_leak")
        self._threshold = float(threshold)

    @property
    def is_on(self) -> bool | None:
        data = self.coordinator.data
        if data.leak_alarm is not None:
            return True
        yesterday = data.yesterday
        if yesterday is None or yesterday.min_hour_l is None:
            return None
        return yesterday.min_hour_l >= self._threshold

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        yesterday = data.yesterday
        return {
            "meter_leak_alarm_since": data.leak_alarm.start.isoformat() if data.leak_alarm else None,
            "threshold_l_per_hour": self._threshold,
            "yesterday_min_hourly_l": yesterday.min_hour_l if yesterday else None,
            "date": yesterday.day.isoformat() if yesterday else None,
        }
