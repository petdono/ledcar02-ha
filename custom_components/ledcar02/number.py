"""Per-strand animation speed."""
import asyncio

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo

from .protocol import speed


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([EffectSpeed(entry.runtime_data, entry.title, n) for n in (1, 2)])


class EffectSpeed(NumberEntity):
    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_assumed_state = True
    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = "%"
    _attr_mode = NumberMode.SLIDER
    _attr_icon = "mdi:speedometer"

    def __init__(self, controller, name, strand):
        self._controller = controller
        self._strand = strand
        self._lock = asyncio.Lock()
        self._latest = None
        self._attr_name = f"LED {strand} effect speed"
        self._attr_unique_id = f"{controller.address}_speed_{strand}"
        self._attr_device_info = DeviceInfo(
            connections={(CONNECTION_BLUETOOTH, controller.address)}, name=name, model="LEDCAR-02"
        )

    async def async_set_native_value(self, value):
        token = self._latest = object()
        async with self._lock:
            if token is not self._latest:
                return
            if await self._controller.send(self.hass, [speed(value, self._strand)]):
                self._attr_native_value = int(value)
                self.async_write_ha_state()
