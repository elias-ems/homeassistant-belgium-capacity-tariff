"""Belgium Capacity Tariff."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.helpers.entity import DeviceInfo, Entity

DOMAIN = "belgium_capacity_tariff"
PLATFORMS = (Platform.NUMBER, Platform.SENSOR)


async def async_setup_entry(hass, entry: ConfigEntry):
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


class TariffEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, entry, key):
        self.entry = entry
        self._attr_translation_key = key
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name="Belgium Capacity Tariff"
        )

    async def async_added_to_hass(self):
        self.async_on_remove(self.entry.add_update_listener(self._updated))

    async def _updated(self, hass, entry):
        self.async_write_ha_state()
