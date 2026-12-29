"""A short-lived BLE session. The owning entity serializes send and close."""
import asyncio
import logging
from time import monotonic

from bleak import BleakClient
from bleak.exc import BleakError
from bleak_retry_connector import establish_connection
from homeassistant.components import bluetooth
from homeassistant.exceptions import HomeAssistantError

from .protocol import CHAR, SERVICE

_LOGGER = logging.getLogger(__name__)
LINK_ERRORS = (BleakError, OSError, TimeoutError)
WRITE_INTERVAL = 0.035


class Session:
    def __init__(self, address):
        self.address = address
        self.client = None
        self.char = None
        self.last_write = 0.0

    async def close(self):
        client, self.client, self.char = self.client, None, None
        if client is not None and client.is_connected:
            try:
                async with asyncio.timeout(4):
                    await client.disconnect()
            except LINK_ERRORS:
                _LOGGER.debug("Disconnect failed for %s", self.address, exc_info=True)

    async def _connect(self, hass):
        def resolve():
            return bluetooth.async_ble_device_from_address(hass, self.address, connectable=True)

        device = resolve()
        if device is None:
            raise HomeAssistantError(
                f"{self.address} is not reachable. Check power and active Bluetooth proxy coverage."
            )
        self.client = await establish_connection(
            BleakClient, device, self.address, max_attempts=2, ble_device_callback=resolve
        )
        service = self.client.services.get_service(SERVICE)
        self.char = service.get_characteristic(CHAR) if service else None
        if not self.char or not {"write", "write-without-response"}.intersection(self.char.properties):
            raise HomeAssistantError(f"{self.address} has no writable FFE1 on FFE0. Check controller model.")

    async def send(self, hass, frames, *, already_on=False):
        warm = self.client is not None and self.client.is_connected
        # Only retry a stale cached link. A fresh connection already has two attempts.
        for attempt in range(2):
            reuse = warm and attempt == 0
            try:
                async with asyncio.timeout(6 if reuse else 25):
                    if not reuse:
                        await self._connect(hass)
                    # A cold start or explicit power command always sends the power frame.
                    batch = frames[1:] if reuse and already_on and len(frames) > 1 else frames
                    response = "write-without-response" not in self.char.properties
                    for packet in batch:
                        wait = self.last_write + WRITE_INTERVAL - monotonic()
                        if wait > 0:
                            await asyncio.sleep(wait)
                        await self.client.write_gatt_char(self.char, packet, response=response)
                        self.last_write = monotonic()
                    return
            except LINK_ERRORS as exc:
                await self.close()
                if not reuse:
                    raise HomeAssistantError(
                        f"LEDCAR-02 {self.address} connection failed ({exc}). "
                        "Close other lighting apps and check the Bluetooth proxy."
                    ) from exc
                _LOGGER.debug("Retrying stale LEDCAR-02 link", exc_info=True)
            except (Exception, asyncio.CancelledError):
                await self.close()
                raise


IDLE_SECONDS = 45


class Controller:
    """One GATT connection, one write lock and one idle timer per physical controller."""

    def __init__(self, address):
        self.address = address
        self._lock = asyncio.Lock()
        self._session = Session(address)
        self._timer = None
        self._removed = False

    def _cancel_idle(self):
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None

    async def _expire(self, token):
        async with self._lock:
            if token is self._timer:
                self._timer = None
                await self._session.close()

    async def shutdown(self):
        self._removed = True
        async with self._lock:
            self._cancel_idle()
            await self._session.close()

    async def send(self, hass, frames, *, already_on=False):
        async with self._lock:
            if self._removed:
                return False
            self._cancel_idle()
            await self._session.send(hass, frames, already_on=already_on)
            if not self._removed:
                timer = asyncio.get_running_loop().call_later(
                    IDLE_SECONDS, lambda: hass.async_create_task(self._expire(timer))
                )
                self._timer = timer
            return not self._removed
