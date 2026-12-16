"""Base entity."""
from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import GestaguaCoordinator


class GestaguaEntity(CoordinatorEntity[GestaguaCoordinator]):
    """Entity attached to the contract's water meter device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: GestaguaCoordinator, key: str) -> None:
        super().__init__(coordinator)
        contract = coordinator.contract
        supply = coordinator.data.supply_type
        self._attr_unique_id = f"{contract.number}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, str(contract.number))},
            name=f"Water meter {supply.meter_number or contract.number}",
            manufacturer="Gestagua · Bluesphere",
            model=supply.name,
            serial_number=supply.meter_number,
            configuration_url="https://bluesphereov.gestagua.es/consumos/contador-inteligente",
        )
