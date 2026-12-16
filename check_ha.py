"""Exercise setup, entities and unload in a disposable Home Assistant instance."""
import asyncio
from datetime import date
import logging
from pathlib import Path
import tempfile

from homeassistant import bootstrap, loader
from homeassistant.core import HomeAssistant

DOMAIN = "ritmic_veresti"


async def check(folder):
    hass = HomeAssistant(folder)
    loader.async_setup(hass)
    hass.config.skip_pip = True
    try:
        assert await bootstrap.async_from_config_dict(
            {"homeassistant": {"time_zone": "Europe/Bucharest"},
             "http": {"server_host": "127.0.0.1"}}, hass
        )
        await hass.async_start()
        flow = hass.config_entries.flow
        form = await flow.async_init(DOMAIN, context={"source": "user"})
        assert form["type"] == "form", form
        result = await flow.async_configure(form["flow_id"], {"village": "veresti"})
        assert result["type"] == "create_entry", result
        await hass.async_block_till_done()
        entry = result["result"]
        assert entry.state.value == "loaded", entry.state
        sensors = [s for s in hass.states.async_all("sensor") if "ritmic" in s.entity_id]
        calendars = [s for s in hass.states.async_all("calendar") if "ritmic" in s.entity_id]
        print([(s.entity_id, s.state) for s in sensors + calendars])
        assert len(sensors) == 5 and len(calendars) == 1
        for sensor in sensors:
            assert date.fromisoformat(sensor.state)
        assert calendars[0].attributes["all_day"]
        duplicate = await flow.async_init(DOMAIN, context={"source": "user"},
                                          data={"village": "veresti"})
        assert duplicate["reason"] == "already_configured", duplicate
        assert await hass.config_entries.async_unload(entry.entry_id)
    finally:
        await hass.async_stop(force=True)


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    with tempfile.TemporaryDirectory() as folder:
        Path(folder, "custom_components").symlink_to(Path("custom_components").resolve())
        asyncio.run(check(folder))
