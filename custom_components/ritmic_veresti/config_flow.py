"""Choose a village in the UI."""
try:
    import probatio as schema
except ImportError:
    import voluptuous as schema

from homeassistant.config_entries import ConfigFlow
from homeassistant.helpers.update_coordinator import UpdateFailed

from . import fetch_feed
from .const import DOMAIN, VILLAGES


class RitmicConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            village = user_input["village"]
            await self.async_set_unique_id(village)
            self._abort_if_unique_id_configured()
            try:
                await fetch_feed(self.hass, village)
            except UpdateFailed:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title=f"Ritmic · {VILLAGES[village]}", data=user_input
                )
        return self.async_show_form(
            step_id="user", errors=errors,
            data_schema=schema.Schema({schema.Required("village"): schema.In(VILLAGES)}),
        )
