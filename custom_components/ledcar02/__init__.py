"""Local control of LEDCAR-02 via Home Assistant Bluetooth."""
from homeassistant.const import Platform

DOMAIN = "ledcar02"
PLATFORMS = [Platform.LIGHT, Platform.NUMBER]


async def async_setup_entry(hass, entry):
    from .transport import Controller

    entry.runtime_data = Controller(entry.data["address"])
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    await entry.runtime_data.shutdown()
    return True
