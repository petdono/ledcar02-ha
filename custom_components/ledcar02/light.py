"""One optimistic RGB light per strand. No writes during setup."""
import asyncio
from homeassistant.components.light import (
    ATTR_BRIGHTNESS, ATTR_EFFECT, ATTR_RGB_COLOR, ColorMode, LightEntity, LightEntityFeature,
)
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from .protocol import EFFECTS, commands



async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([LedcarLight(entry.runtime_data, entry.title, n) for n in (1, 2)])


class LedcarLight(LightEntity):
    _attr_has_entity_name = True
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

    def __init__(self, controller, name, strand):
        self._controller = controller
        self._strand = strand
        # Power state is independent of the BLE session and HA's logical on/off.
        self._awake = False
        self._attr_name = f"LED {strand}"
        self._lock = asyncio.Lock()
        self._pending = None
        address = controller.address
        # Keep the registered light from 0.1.x so automations keep working.
        self._attr_unique_id = address if strand == 1 else f"{address}_led2"
        self._attr_device_info = DeviceInfo(
            connections={(CONNECTION_BLUETOOTH, address)}, name=name, model="LEDCAR-02"
        )

    async def _send(self, frames):
        return await self._controller.send(self.hass, frames)

    async def async_turn_off(self, **kwargs):
        self._pending = None
        async with self._lock:
            if not await self._send(commands(False, strand=self._strand)):
                return
            self._attr_is_on = False
            self.async_write_ha_state()

    async def async_turn_on(self, **kwargs):
        level = kwargs.get(ATTR_BRIGHTNESS)
        if level == 0:
            await self.async_turn_off()
            return
        # When a slider floods the queue, discard intermediate pending values.
        # Preserve ordering across power, scene and effect changes.
        keys = frozenset(kwargs)
        slider = keys in ({ATTR_RGB_COLOR}, {ATTR_BRIGHTNESS}, {ATTR_RGB_COLOR, ATTR_BRIGHTNESS})
        pending = {"keys": keys, "skip": False}
        if slider and self._pending and self._pending["keys"] == keys:
            self._pending["skip"] = True
        self._pending = pending if slider else None
        async with self._lock:
            if pending["skip"]:
                return
            if self._pending is pending:
                self._pending = None
            rgb = kwargs.get(ATTR_RGB_COLOR)
            effect = kwargs.get(ATTR_EFFECT)
            if effect == "Solid":
                rgb = rgb or self._attr_rgb_color or (255, 255, 255)
            elif effect is not None:
                rgb = None
            elif rgb is not None:
                effect = "Solid"
            if level is None and self._attr_is_on is not True:
                level = self._attr_brightness or 255
            frames = commands(True, rgb, level, effect, strand=self._strand, wake=not self._awake)
            if not frames or not await self._send(frames):
                return
            self._awake = True
            self._attr_is_on = True
            if level is not None:
                self._attr_brightness = level
            if rgb is not None:
                self._attr_rgb_color = tuple(rgb)
            if effect is not None:
                self._attr_effect = effect
            self.async_write_ha_state()
