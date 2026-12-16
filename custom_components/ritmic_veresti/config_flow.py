"""Choose a municipality, then a locality or street when required."""
import re

from aiohttp import ClientError
try:
    import probatio as schema
except ImportError:
    import voluptuous as schema

from homeassistant.config_entries import ConfigFlow
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import UpdateFailed

from . import fetch_feed
from .const import BASE, DOMAIN


class RitmicConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self):
        self.areas = {}
        self.uat = None

    async def async_step_user(self, user_input=None):
        if not self.areas:
            try:
                async with async_get_clientsession(self.hass).get(
                    f"{BASE}/index.json", timeout=15
                ) as response:
                    response.raise_for_status()
                    catalog = await response.json()
                for row in catalog:
                    if row.get("operator", "Ritmic") != "Ritmic":
                        continue
                    if not re.fullmatch(r"[a-z0-9-]+", row["id"]):
                        raise ValueError("Invalid area ID")
                    self.areas.setdefault(row["uat"], {})[row["id"]] = row["name"]
                if not self.areas:
                    raise ValueError("No areas")
            except (ClientError, TimeoutError, ValueError, TypeError, KeyError):
                return self.async_abort(reason="cannot_connect")

        if user_input is not None:
            self.uat = user_input["uat"]
            if self.uat == "Suceava":
                return await self.async_step_street()
            if len(self.areas[self.uat]) > 1:
                return await self.async_step_area()
            return await self._create(next(iter(self.areas[self.uat])), "user")
        return self._form("user")

    async def async_step_area(self, user_input=None):
        if user_input is None:
            return self._form("area")
        return await self._create(user_input["village"], "area")

    async def async_step_street(self, user_input=None):
        if user_input is None:
            return self._form("street")
        return await self._create(user_input["village"], "street")

    def _form(self, step, errors=None):
        if step == "user":
            key, choices = "uat", {name: name for name in self.areas}
        else:
            key, choices = "village", self.areas[self.uat]
        return self.async_show_form(
            step_id=step, errors=errors or {},
            data_schema=schema.Schema({schema.Required(key): schema.In(choices)}),
        )

    async def _create(self, slug, step):
        await self.async_set_unique_id(slug)
        self._abort_if_unique_id_configured()
        try:
            feed = await fetch_feed(self.hass, slug)
        except UpdateFailed:
            return self._form(step, {"base": "cannot_connect"})
        return self.async_create_entry(title=f"Ritmic · {feed['name']}", data={"village": slug})
