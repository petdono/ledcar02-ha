"""One active connection per command batch, with serialized writes."""
import asyncio
import logging
from bleak import BleakClient
from bleak.exc import BleakError
from bleak_retry_connector import establish_connection
from homeassistant.components import bluetooth
from homeassistant.exceptions import HomeAssistantError
from .protocol import CHAR, SERVICE

_LOGGER = logging.getLogger(__name__)


async def send(hass, address, frames):
    def resolve():
        return bluetooth.async_ble_device_from_address(hass, address, connectable=True)

    device = resolve()
    if device is None:
        raise HomeAssistantError(f"{address} is not reachable. Check power and active Bluetooth proxy coverage.")
    try:
        async with asyncio.timeout(25):
            client = await establish_connection(
                BleakClient, device, address, max_attempts=2, ble_device_callback=resolve
            )
            try:
                service = client.services.get_service(SERVICE)
                char = service.get_characteristic(CHAR) if service else None
                if not char or not {"write", "write-without-response"}.intersection(char.properties):
                    raise HomeAssistantError(f"{address} has no writable FFE1 on FFE0. Check controller model.")
                for packet in frames:
                    await client.write_gatt_char(char, packet, response="write" in char.properties)
                    await asyncio.sleep(0.08)
            finally:
                try:
                    async with asyncio.timeout(4):
                        await client.disconnect()
                except (BleakError, OSError, TimeoutError):
                    _LOGGER.debug("Disconnect failed for %s", address, exc_info=True)
    except (BleakError, OSError, TimeoutError) as exc:
        raise HomeAssistantError(
            f"LEDCAR-02 {address} Bluetooth command failed ({type(exc).__name__}: {exc}). "
            "Close other controller apps and check the proxy."
        ) from exc
