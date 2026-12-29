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
    "homeassistant.const": NS(Platform=NS(LIGHT="light", NUMBER="number")),
    "homeassistant.components": NS(bluetooth=bt),
    "homeassistant.components.number": NS(NumberEntity=object, NumberMode=NS(SLIDER="slider")),
    "homeassistant.components.light": NS(
        ATTR_BRIGHTNESS="brightness", ATTR_EFFECT="effect", ATTR_RGB_COLOR="rgb_color",
        ColorMode=NS(RGB="rgb"), LightEntity=object, LightEntityFeature=NS(EFFECT=4)),
    "homeassistant.exceptions": NS(HomeAssistantError=HAError),
    "homeassistant.helpers.device_registry": NS(CONNECTION_BLUETOOTH="bt", DeviceInfo=dict),
    "bleak_retry_connector": NS(establish_connection=AsyncMock()),
})
from custom_components.ledcar02 import config_flow, light, number, protocol as p, transport
from bleak.exc import BleakError


class Checks(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.dev = NS(name="LEDCAR-02-xxxx", address="AA:BB:CC:DD:EE:FF")
        self.controller = transport.Controller(self.dev.address)
        self.light = light.LedcarLight(self.controller, self.dev.name, 1)
        self.light.hass = NS(async_create_task=asyncio.create_task)
        self.light.async_write_ha_state = Mock()
        bt.async_ble_device_from_address = Mock(return_value=self.dev)
        self.client = Mock(is_connected=True, disconnect=AsyncMock(), write_gatt_char=AsyncMock())
        self.char = NS(properties=["write"])
        self.client.services.get_service.return_value.get_characteristic.return_value = self.char
        transport.establish_connection = AsyncMock(return_value=self.client)

    async def asyncTearDown(self):
        await self.controller.shutdown()

    def test_effect_catalog(self):
        self.assertEqual(len(p.EFFECTS), 212)
        self.assertEqual(set(p.EFFECTS.values()), {None, 255, *range(1, 211)})
        self.assertEqual(p.EFFECTS["Rainbow fade"], 81)
        self.assertEqual(p.EFFECTS["Auto"], 255)

    def packets(self):
        return [call.args[1] for call in self.client.write_gatt_char.await_args_list]

    async def test_soft_toggle_after_disconnect(self):
        await self.light.async_turn_on(brightness=102, effect="Rainbow fade")
        await self.light.async_turn_off()
        self.assertFalse(self.light._attr_is_on)
        await self.controller._expire(self.controller._timer)
        await self.light.async_turn_on()
        self.assertEqual([f[1] for f in self.packets()], [4,3,1,1,1])
        self.assertEqual([f[2] for f in self.packets()[-3:]], [40,0,40])
        self.assertEqual(self.light._attr_effect, "Rainbow fade")
        self.assertTrue(self.light._attr_is_on)

    async def test_off_before_first_wake(self):
        await self.light.async_turn_off()
        await self.light.async_turn_on()
        await self.light.async_turn_on()
        self.assertEqual([f[1:3].hex() for f in self.packets()], ["0100","0401","0164"])

    async def test_strand_levels(self):
        other = light.LedcarLight(self.controller, self.dev.name, 2)
        other.hass = self.light.hass
        other.async_write_ha_state = Mock()
        await self.light.async_turn_on(brightness=51)
        await other.async_turn_on(brightness=204)
        await self.light.async_turn_on(brightness=0)
        await other.async_turn_off()
        await self.light.async_turn_on(brightness=153)
        await other.async_turn_on(rgb_color=(1,2,3))
        self.assertEqual([(f[7], f[2]) for f in self.packets() if f[1] == 1],
                         [(1,20),(2,80),(1,0),(2,0),(1,60),(2,80)])
        self.assertEqual(sum(f[1] == 4 for f in self.packets()), 2)

    async def test_reuse(self):
        await self.light.async_turn_on()
        await self.light.async_turn_on(brightness=128)
        await self.light.async_turn_on(rgb_color=(1,2,3))
        transport.establish_connection.assert_awaited_once()
        self.assertEqual([c.args[1][1] for c in self.client.write_gatt_char.await_args_list], [4,1,1,7])

    async def test_retry(self):
        await self.light.async_turn_on()
        self.client.write_gatt_char.side_effect = [BleakError("stale"), None, None]
        await self.light.async_turn_on(effect="Auto")
        self.assertEqual(transport.establish_connection.await_count, 2)
        self.client.write_gatt_char.assert_awaited_with(self.char, p.frame(3,255), response=True)

    async def test_idle(self):
        await self.light.async_turn_on()
        first = self.controller._timer
        await self.light.async_turn_off()
        await self.controller._expire(first)
        self.client.disconnect.assert_not_awaited()
        await self.controller._expire(self.controller._timer)
        self.client.disconnect.assert_awaited_once()
        await self.light.async_turn_on()
        self.assertEqual(transport.establish_connection.await_count, 2)

    async def test_unload(self):
        await self.light.async_turn_on()
        timer = self.controller._timer
        await self.controller.shutdown()
        self.assertTrue(timer.cancelled())
        self.client.disconnect.assert_awaited_once()

    async def test_slider_burst(self):
        await asyncio.gather(*(self.light.async_turn_on(brightness=n) for n in range(1, 41)))
        self.assertEqual(self.light._attr_brightness, 40)
        self.assertLessEqual(self.client.write_gatt_char.await_count, 3)

    async def test_slider_order(self):
        await asyncio.gather(self.light.async_turn_on(), self.light.async_turn_on(brightness=45),
                             self.light.async_turn_off(), self.light.async_turn_on(brightness=60))
        self.assertEqual([c.args[1][1] for c in self.client.write_gatt_char.await_args_list], [4,1,1,1,1])

    async def test_two_lights_one_connection(self):
        other = light.LedcarLight(self.controller, self.dev.name, 2)
        other.hass = self.light.hass
        other.async_write_ha_state = Mock()
        self.assertEqual(self.light._attr_unique_id, self.dev.address)
        self.assertNotEqual(other._attr_unique_id, self.light._attr_unique_id)
        await asyncio.gather(self.light.async_turn_on(rgb_color=(255,0,0)),
                             other.async_turn_on(rgb_color=(0,0,255)))
        await other.async_turn_off()
        packets = [c.args[1] for c in self.client.write_gatt_char.await_args_list]
        self.assertEqual([pkt[7] for pkt in packets], [1,1,1,2,2,2,2])
        self.assertEqual(packets[4].hex(), "7b070000ff00ff02bf")
        self.assertTrue(self.light._attr_is_on)
        self.assertFalse(other._attr_is_on)
        transport.establish_connection.assert_awaited_once()

    async def test_speed(self):
        control = number.EffectSpeed(self.controller, self.dev.name, 2)
        control.hass = self.light.hass
        control.async_write_ha_state = Mock()
        await control.async_set_native_value(55)
        packet = self.client.write_gatt_char.await_args.args[1]
        self.assertEqual(packet.hex(), "7b023700ffffff02bf")
        self.assertEqual(control._attr_native_value, 55)

    def test_all_outputs(self):
        for channel in (1,2):
            for name, mode in p.EFFECTS.items():
                for pkt in p.commands(True,(1,2,3),64,name,strand=channel):
                    self.assertEqual(len(pkt),9)
                    self.assertEqual(pkt[-2:], bytes([channel,191]))
        with self.assertRaises(ValueError):
            p.commands(False, strand=3)

    def test_metadata(self):
        self.assertEqual(json.loads((base / "manifest.json").read_text())["domain"], "ledcar02")
        self.assertEqual(json.loads((base / "strings.json").read_text()),
                         json.loads((base / "translations/en.json").read_text()))

    def test_packets(self):
        self.assertEqual([v.hex() for v in p.commands(True, (1, 2, 3), 128)],
                         ["7b0401ffffffff01bf", "7b0701020300ff01bf", "7b013200ffffff01bf"])
        self.assertEqual(p.commands(False)[0].hex(), "7b010000ffffff01bf")
        for i in range(1, 256):
            self.assertTrue(1 <= p.commands(True, brightness=i)[1][2] <= 100)
        for name, mode in p.EFFECTS.items():
            if mode:
                self.assertEqual(p.commands(True, effect=name)[1], bytes([123,3,mode,255,255,255,255,1,191]))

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
        self.client.disconnect.assert_not_awaited()
        self.client.services.get_service.assert_called_with(p.SERVICE)

    async def test_effect_without_response(self):
        self.char.properties = ["write-without-response"]
        await self.light.async_turn_on(effect="Rainbow fade")
        self.client.write_gatt_char.assert_any_await(self.char, p.frame(3,81), response=False)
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
        self.assertEqual([c.args[1][1] for c in self.client.write_gatt_char.await_args_list],[4,7,1,1])
        self.assertFalse(self.light._attr_is_on)


if __name__ == "__main__":
    unittest.main()
