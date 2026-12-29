"""Offline checks. Run in an isolated Python environment with bleak and voluptuous."""
import asyncio
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, Mock

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
base = root / "custom_components" / "ledcar02"


class Flow:
    def __init_subclass__(cls, **kwargs):
        pass

    def __init__(self):
        self.context = {}
        self.hass = object()
        self.async_set_unique_id = AsyncMock()
        self._abort_if_unique_id_configured = Mock()
        self._async_current_ids = lambda: set()
        self.async_show_form = self.async_create_entry = self.async_abort = lambda **kw: kw


class HAError(Exception):
    pass


bt = NS()
sys.modules.update({
    "homeassistant": NS(config_entries=NS(ConfigFlow=Flow)),
    "homeassistant.const": NS(Platform=NS(LIGHT="light")),
    "homeassistant.components": NS(bluetooth=bt),
    "homeassistant.components.light": NS(
        ATTR_BRIGHTNESS="brightness", ATTR_EFFECT="effect", ATTR_RGB_COLOR="rgb_color",
        ColorMode=NS(RGB="rgb"), LightEntity=object, LightEntityFeature=NS(EFFECT=4)),
    "homeassistant.exceptions": NS(HomeAssistantError=HAError),
    "homeassistant.helpers.device_registry": NS(CONNECTION_BLUETOOTH="bt", DeviceInfo=dict),
    "bleak_retry_connector": NS(establish_connection=AsyncMock()),
})
from custom_components.ledcar02 import config_flow, light, protocol as p, transport
from bleak.exc import BleakError


class Checks(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.dev = NS(name="LEDCAR-02-xxxx", address="AA:BB:CC:DD:EE:FF")
        self.light = light.LedcarLight(self.dev.address, self.dev.name)
        self.light.hass = object()
        self.light.async_write_ha_state = Mock()
        bt.async_ble_device_from_address = Mock(return_value=self.dev)
        self.client = Mock(disconnect=AsyncMock(), write_gatt_char=AsyncMock())
        self.char = NS(properties=["write"])
        self.client.services.get_service.return_value.get_characteristic.return_value = self.char
        transport.establish_connection = AsyncMock(return_value=self.client)

    def test_metadata(self):
        self.assertEqual(json.loads((base / "manifest.json").read_text())["domain"], "ledcar02")
        self.assertEqual(json.loads((base / "strings.json").read_text()),
                         json.loads((base / "translations/en.json").read_text()))

    def test_packets(self):
        self.assertEqual([v.hex() for v in p.commands(True, (1, 2, 3), 128)],
                         ["7b0401ffffffffffbf", "7b0701020300ffffbf", "7b013200ffffffffbf"])
        self.assertEqual(p.commands(False)[0].hex(), "7b0400ffffffffffbf")
        for i in range(1, 256):
            self.assertTrue(1 <= p.commands(True, brightness=i)[1][2] <= 100)
        for name, mode in p.EFFECTS.items():
            if mode:
                self.assertEqual(p.commands(True, effect=name)[1], bytes([123,3,mode,255,255,255,255,255,191]))

    async def test_discovery(self):
        flow = config_flow.LedcarFlow()
        self.assertEqual((await flow.async_step_bluetooth(self.dev))["step_id"], "confirm")
        self.assertEqual((await flow.async_step_confirm({}))["data"]["address"], self.dev.address)
        self.assertFalse(config_flow.matches("LEDCAR-01"))
        self.assertFalse(config_flow.matches("LEDCAR-020"))
        transport.establish_connection.assert_not_called()

    async def test_picker(self):
        flow = config_flow.LedcarFlow()
        bt.async_discovered_service_info = Mock(return_value=[self.dev])
        form = await flow.async_step_user()
        data = form["data_schema"]({"address": self.dev.address})
        self.assertEqual((await flow.async_step_user(data))["title"], self.dev.name)

    async def test_color(self):
        await self.light.async_turn_on(rgb_color=(16,32,64), brightness=128)
        self.assertEqual(self.light._attr_effect, "Solid")
        self.assertEqual(self.client.write_gatt_char.await_count, 3)
        self.client.disconnect.assert_awaited_once()
        self.client.services.get_service.assert_called_with(p.SERVICE)

    async def test_effect_without_response(self):
        self.char.properties = ["write-without-response"]
        await self.light.async_turn_on(effect="Rainbow fade")
        self.client.write_gatt_char.assert_awaited_with(self.char, p.frame(3,81), response=False)
        await self.light.async_turn_on(brightness=0)
        self.assertFalse(self.light._attr_is_on)

    async def test_missing_proxy(self):
        bt.async_ble_device_from_address.return_value = None
        with self.assertRaises(HAError):
            await self.light.async_turn_on()
        transport.establish_connection.assert_not_called()

    async def test_wrong_service(self):
        self.client.services.get_service.return_value = None
        with self.assertRaises(HAError):
            await self.light.async_turn_on()
        self.client.write_gatt_char.assert_not_called()
        self.client.disconnect.assert_awaited_once()

    async def test_failure(self):
        self.client.write_gatt_char.side_effect = BleakError("link lost")
        with self.assertRaises(HAError):
            await self.light.async_turn_off()
        self.assertIsNone(self.light._attr_is_on)
        self.client.disconnect.assert_awaited_once()

    async def test_sequence(self):
        await asyncio.gather(self.light.async_turn_on(rgb_color=(255,0,0)), self.light.async_turn_off())
        self.assertEqual([c.args[1][1] for c in self.client.write_gatt_char.await_args_list],[4,7,4])
        self.assertFalse(self.light._attr_is_on)


if __name__ == "__main__":
    unittest.main()
