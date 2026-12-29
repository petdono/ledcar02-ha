"""One optimistic RGB light per controller. No writes during setup."""
import asyncio
from homeassistant.components.light import (
    ATTR_BRIGHTNESS, ATTR_EFFECT, ATTR_RGB_COLOR, ColorMode, LightEntity, LightEntityFeature,
)
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from .protocol import EFFECTS, commands
from .transport import send


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([LedcarLight(entry.data["address"], entry.title)])


class LedcarLight(LightEntity):
    _attr_has_entity_name = True
    _attr_name = None
    _attr_should_poll = False
    _attr_assumed_state = True
    _attr_supported_color_modes = {ColorMode.RGB}
    _attr_color_mode = ColorMode.RGB
    _attr_supported_features = LightEntityFeature.EFFECT
    _attr_effect_list = list(EFFECTS)
    _attr_is_on = None
    _attr_rgb_color = None
    _attr_brightness = None
    _attr_effect = None

    def __init__(self, address, name):
        self._address = address
        self._lock = asyncio.Lock()
        self._attr_unique_id = address
        self._attr_device_info = DeviceInfo(
            connections={(CONNECTION_BLUETOOTH, address)}, name=name, model="LEDCAR-02"
        )

    async def async_turn_off(self, **kwargs):
        async with self._lock:
            await send(self.hass, self._address, commands(False))
            self._attr_is_on = False
            self.async_write_ha_state()

    async def async_turn_on(self, **kwargs):
        level = kwargs.get(ATTR_BRIGHTNESS)
        if level == 0:
            await self.async_turn_off()
            return
        async with self._lock:
            rgb = kwargs.get(ATTR_RGB_COLOR)
            effect = kwargs.get(ATTR_EFFECT)
            if effect == "Solid":
                rgb = rgb or self._attr_rgb_color or (255, 255, 255)
            elif effect is not None:
                rgb = None
            elif rgb is not None:
                effect = "Solid"
            await send(self.hass, self._address, commands(True, rgb, level, effect))
            self._attr_is_on = True
            if level is not None:
                self._attr_brightness = level
            if rgb is not None:
                self._attr_rgb_color = tuple(rgb)
            if effect is not None:
                self._attr_effect = effect
            self.async_write_ha_state()
