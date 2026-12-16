"""Ritmic household collection schedules for Suceava county."""
import logging
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from aiohttp import ClientError
from homeassistant.const import Platform
from homeassistant.core import callback
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_utc_time_change
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.loader import async_get_integration
from homeassistant.setup import async_when_setup
from homeassistant.util import dt as dt_util

from .const import BASE, BINS, DOMAIN

PLATFORMS = [Platform.SENSOR, Platform.CALENDAR]


async def async_setup(hass, config):
    """Offer the dashboard card once, even with multiple routes."""
    async_when_setup(hass, "frontend", _register_card)
    return True


async def _register_card(hass, _component):
    """Only serve the bundled, versioned module when the UI is enabled."""
    from homeassistant.components.frontend import add_extra_js_url
    from homeassistant.components.http import StaticPathConfig

    version = (await async_get_integration(hass, DOMAIN)).version
    url = f"/ritmic_veresti/ritmic-suceava-card-{version}.js"
    module = Path(__file__).with_name("ritmic-suceava-card.js")
    await hass.http.async_register_static_paths([StaticPathConfig(url, str(module), True)])
    add_extra_js_url(hass, url)


async def fetch_feed(hass, village):
    """Read the village feed and reject expired or incompatible data."""
    try:
        async with async_get_clientsession(hass).get(
            f"{BASE}/{village}.json", timeout=15
        ) as response:
            if response.status == 404:
                raise ConfigEntryError(
                    "Traseu indisponibil. Pentru alți operatori instalează Salubritate Suceava "
                    "din https://github.com/paulramm88/salubritate-suceava"
                )
            response.raise_for_status()
            feed = await response.json()
        if feed.get("operator", "Ritmic") != "Ritmic":
            raise ConfigEntryError("Acest traseu a fost mutat în Salubritate Suceava.")
        zone = await dt_util.async_get_time_zone("Europe/Bucharest")
        now = datetime.now(UTC)
        generated = datetime.fromisoformat(feed["generated_at"])
        if (feed["version"] != 1 or feed["id"] != village or not feed["village"]
                or feed["timezone"] != "Europe/Bucharest"
                or date.fromisoformat(feed["through"]) < now.astimezone(zone).date()
                or not timedelta(minutes=-10) <= now - generated <= timedelta(hours=48)):
            raise ValueError("Invalid or outdated schedule")
        rows = []
        for pickup in feed["pickups"]:
            day = date.fromisoformat(pickup["date"])
            bins = tuple(pickup["bins"])
            scope = pickup["scope"]
            if (not bins or any(b not in BINS for b in bins)
                    or scope not in ("door", "point")):
                raise ValueError("Invalid pickup")
            rows.append((day, scope, bins))
        if not rows:
            raise ValueError("Empty schedule")
        return {"rows": sorted(rows), "generated": generated, "zone": zone,
                "projected": {date.fromisoformat(p["date"]) for p in feed["pickups"]
                              if p.get("projected") is True},
                "name": feed["village"], "operator": feed.get("operator", "Ritmic"),
                "note": feed.get("note", ""), "source": feed["source"]}
    except (ClientError, TimeoutError, ValueError, TypeError, KeyError) as err:
        raise UpdateFailed("Collection schedule unavailable or outdated") from err


async def async_setup_entry(hass, entry):
    if "manual" in entry.data:
        raise ConfigEntryError(
            "Reintrodu programul manual în Salubritate Suceava. "
            "https://github.com/paulramm88/salubritate-suceava"
        )
    village = entry.data["village"]
    coordinator = DataUpdateCoordinator(
        hass, logging.getLogger(__name__), name=f"{DOMAIN}_{village}", config_entry=entry,
        update_interval=timedelta(hours=1), update_method=lambda: fetch_feed(hass, village),
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    @callback
    def rollover(instant):
        if instant.astimezone(coordinator.data["zone"]).hour == 0:
            coordinator.async_update_listeners()

    entry.async_on_unload(async_track_utc_time_change(hass, rollover, hour=[21, 22],
                                                      minute=0, second=0))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
