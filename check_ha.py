"""Exercise setup, entities and unload in a disposable Home Assistant instance."""
import asyncio
from datetime import UTC, date, datetime, timedelta
import logging
from pathlib import Path
import tempfile

from homeassistant import bootstrap, loader
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession

DOMAIN = "ritmic_veresti"


async def check(folder):
    hass = HomeAssistant(folder)
    loader.async_setup(hass)
    hass.config.skip_pip = True
    try:
        assert await bootstrap.async_from_config_dict(
            {"homeassistant": {"time_zone": "Europe/Bucharest"}, "frontend": {},
             "http": {"server_host": "127.0.0.1"}}, hass
        )
        await hass.async_start()
        flow = hass.config_entries.flow

        async def configure(uat, slug=None):
            form = await flow.async_init(DOMAIN, context={"source": "user"})
            assert form["type"] == "form", form
            result = await flow.async_configure(form["flow_id"], {"uat": uat})
            if slug:
                assert result["step_id"] == ("street" if uat == "Suceava" else "area")
                result = await flow.async_configure(result["flow_id"], {"village": slug})
            return result

        result = await configure("Verești", "veresti")
        assert result["type"] == "create_entry", result
        await hass.async_block_till_done()
        entry = result["result"]
        assert entry.state.value == "loaded", entry.state
        sensors = [s for s in hass.states.async_all("sensor") if "ritmic" in s.entity_id]
        calendars = [s for s in hass.states.async_all("calendar") if "ritmic" in s.entity_id]
        print([(s.entity_id, s.state) for s in sensors + calendars])
        assert len(sensors) == 5 and len(calendars) == 1
        modules = hass.data[DATA_EXTRA_MODULE_URL]
        urls = [url for url in modules.urls if url.startswith("/ritmic_veresti/")]
        assert len(urls) == 1, urls
        async with async_get_clientsession(hass).get("http://127.0.0.1:8123" + urls[0]) as response:
            assert response.status == 200 and "javascript" in response.content_type
            assert await response.read() == Path("custom_components", DOMAIN, "ritmic-suceava-card.js").read_bytes()
        print("Dashboard module loaded", urls[0])
        def verify_card(sensors, count):
            feeds = [s for s in sensors if "ritmic" in s.attributes]
            assert len(feeds) == 1
            data = feeds[0].attributes["ritmic"]
            values = data["pickups"].values()
            assert data["route"] and data["name"] and len(values) == count - 1
            assert min(v["date"] for v in values if v["scope"] == "door") == feeds[0].state
            assert sorted(v["date"] for v in values) == sorted(s.state for s in sensors if s != feeds[0])
            return data

        assert verify_card(sensors, 5)["pickups"]["green"]["scope"] == "point"
        for sensor in sensors:
            assert date.fromisoformat(sensor.state)
        assert calendars[0].attributes["all_day"]
        now = datetime.now(UTC)
        calendar_id = calendars[0].entity_id
        response = await hass.services.async_call(
            "calendar", "get_events",
            {"entity_id": calendar_id, "start_date_time": now.isoformat(),
             "end_date_time": (now + timedelta(days=30)).isoformat()},
            blocking=True, return_response=True,
        )
        events = response[calendar_id]["events"]
        assert events and all("sticlă" not in e["summary"] for e in events)
        assert any("Neagră" in e["summary"] for e in events)
        assert any("Galbenă" in e["summary"] for e in events)
        duplicate = await configure("Verești", "veresti")
        assert duplicate["reason"] == "already_configured", duplicate
        assert await hass.config_entries.async_unload(entry.entry_id)
        for uat, slug, count in (("Salcea", "plopeni", 5), ("Șcheia", "mihoveni", 4),
                                 ("Moara", None, 4), ("Suceava", "suceava-depoului", 2)):
            result = await configure(uat, slug)
            assert result["type"] == "create_entry", result
            await hass.async_block_till_done()
            entry = result["result"]
            assert entry.state.value == "loaded", entry.state
            entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
            sensors = [hass.states.get(e.entity_id) for e in entities if e.domain == "sensor"]
            assert len([e for e in entities if e.domain == "calendar"]) == 1
            print(uat, [(s.entity_id, s.state) for s in sensors])
            assert len(sensors) == count
            verify_card(sensors, count)
            assert [url for url in modules.urls if url.startswith("/ritmic_veresti/")] == urls
            assert all(date.fromisoformat(s.state) for s in sensors)
            assert await hass.config_entries.async_unload(entry.entry_id)
    finally:
        await hass.async_stop(force=True)


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    with tempfile.TemporaryDirectory() as folder:
        Path(folder, "custom_components").symlink_to(Path("custom_components").resolve())
        asyncio.run(check(folder))
