"""Only offer controllers advertising the LEDCAR-02 family name."""
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components import bluetooth
from . import DOMAIN


def matches(name):
    return name == "LEDCAR-02" or (name or "").startswith("LEDCAR-02-")


class LedcarFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1
    _choices = None

    async def async_step_bluetooth(self, discovery_info):
        if not matches(discovery_info.name):
            return self.async_abort(reason="unsupported")
        self._address = discovery_info.address
        self._name = discovery_info.name
        await self.async_set_unique_id(self._address)
        self._abort_if_unique_id_configured()
        self.context["title_placeholders"] = {"name": self._name}
        return await self.async_step_confirm()

    async def async_step_confirm(self, user_input=None):
        if user_input is not None:
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=self._name, data={"address": self._address})
        return self.async_show_form(
            step_id="confirm", data_schema=vol.Schema({}),
            description_placeholders={"name": self._name, "address": self._address},
        )

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            address = user_input["address"]
            await self.async_set_unique_id(address)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title=self._choices[address], data={"address": address})
        known = self._async_current_ids()
        self._choices = {
            info.address: info.name
            for info in bluetooth.async_discovered_service_info(self.hass, connectable=True)
            if matches(info.name) and info.address not in known
        }
        if not self._choices:
            return self.async_abort(reason="no_devices_found")
        labels = {a: f"{n} ({a})" for a, n in self._choices.items()}
        return self.async_show_form(step_id="user", data_schema=vol.Schema({
            vol.Required("address"): vol.In(labels)
        }))
