"""Next collection date for households and each container."""
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity

from .const import BINS
from .entity import RitmicEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, async_add_entities):
    available = {b for _, _, bins in entry.runtime_data.data["rows"] for b in bins}
    names = {"door": "Următoarea ridicare la poartă"}
    names.update({k: v for k, v in BINS.items() if k in available})
    async_add_entities([PickupSensor(entry, key, name) for key, name in names.items()])


class PickupSensor(RitmicEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.DATE
    _attr_icon = "mdi:trash-can-outline"

    def __init__(self, entry, key, name):
        super().__init__(entry, key, name)
        self.key = key

    def upcoming(self):
        today = self.today
        for day, scope, bins in self.coordinator.data["rows"]:
            if day >= today and (scope == "door" if self.key == "door" else self.key in bins):
                yield day, bins

    @property
    def native_value(self):
        return next((day for day, _ in self.upcoming()), None)

    @property
    def extra_state_attributes(self):
        first = self.native_value
        bins = {b for day, group in self.upcoming() if day == first for b in group}
        return {"pubele": [BINS[b] for b in BINS if b in bins],
                "operator": self.coordinator.data["operator"],
                "sursa": self.coordinator.data["source"],
                "observatii": self.coordinator.data["note"],
                "actualizat": self.coordinator.data["generated"].isoformat()}
