"""Sensors with the consumption summary of the last complete day (telereadings arrive a day late)."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription
from homeassistant.const import EntityCategory, UnitOfVolume
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import GestaguaConfigEntry
from .coordinator import GestaguaData
from .entity import GestaguaEntity


@dataclass(frozen=True, kw_only=True)
class GestaguaSensorDescription(SensorEntityDescription):
    value_fn: Callable[[GestaguaData], Any]
    attrs_fn: Callable[[GestaguaData], dict[str, Any]] | None = None


def _yesterday_attrs(data: GestaguaData) -> dict[str, Any]:
    if data.yesterday is None:
        return {}
    return {"date": data.yesterday.day.isoformat(), "hours_with_data": data.yesterday.hours_with_data}


SENSORS: tuple[GestaguaSensorDescription, ...] = (
    GestaguaSensorDescription(
        key="yesterday_consumption",
        device_class=SensorDeviceClass.WATER,
        native_unit_of_measurement=UnitOfVolume.LITERS,
        suggested_display_precision=0,
        value_fn=lambda d: d.yesterday.total_l if d.yesterday else None,
        attrs_fn=_yesterday_attrs,
    ),
    GestaguaSensorDescription(
        key="yesterday_night_consumption",
        device_class=SensorDeviceClass.WATER,
        native_unit_of_measurement=UnitOfVolume.LITERS,
        suggested_display_precision=0,
        value_fn=lambda d: d.yesterday.night_l if d.yesterday else None,
        attrs_fn=_yesterday_attrs,
    ),
    GestaguaSensorDescription(
        key="yesterday_min_hourly",
        device_class=SensorDeviceClass.WATER,
        native_unit_of_measurement=UnitOfVolume.LITERS,
        suggested_display_precision=1,
        value_fn=lambda d: d.yesterday.min_hour_l if d.yesterday else None,
        attrs_fn=_yesterday_attrs,
    ),
    GestaguaSensorDescription(
        key="last_7_days_consumption",
        device_class=SensorDeviceClass.WATER,
        native_unit_of_measurement=UnitOfVolume.LITERS,
        suggested_display_precision=0,
        value_fn=lambda d: d.last_7_days_l,
    ),
    GestaguaSensorDescription(
        key="last_reading",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda d: d.last_reading,
    ),
    GestaguaSensorDescription(
        key="active_alarms",
        value_fn=lambda d: len(d.alarms) + len(d.active_meter_alarms),
        attrs_fn=lambda d: {
            "meter_alarms": [
                {"code": a.code, "description": a.description, "since": a.start.isoformat()}
                for a in d.active_meter_alarms
            ],
            "telereading_alarms": d.alarms,
        },
    ),
    GestaguaSensorDescription(
        key="last_meter_alarm",
        value_fn=lambda d: d.meter_alarms[0].description if d.meter_alarms else None,
        attrs_fn=lambda d: {
            "code": d.meter_alarms[0].code,
            "start": d.meter_alarms[0].start.isoformat(),
            "end": d.meter_alarms[0].end.isoformat() if d.meter_alarms[0].end else None,
            "active": d.meter_alarms[0].active,
            "history_90_days": [
                {"description": a.description, "start": a.start.isoformat(), "end": a.end.isoformat() if a.end else None}
                for a in d.meter_alarms[:20]
            ],
        }
        if d.meter_alarms
        else {},
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: GestaguaConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(GestaguaSensor(coordinator, description) for description in SENSORS)


class GestaguaSensor(GestaguaEntity, SensorEntity):
    entity_description: GestaguaSensorDescription

    def __init__(self, coordinator, description: GestaguaSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        if self.entity_description.attrs_fn is None:
            return None
        return self.entity_description.attrs_fn(self.coordinator.data)
