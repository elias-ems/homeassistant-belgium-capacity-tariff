"""Seasonal endpoints."""

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import EntityCategory
from homeassistant.exceptions import ServiceValidationError

from . import TariffEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Endpoint(entry, key) for key in ("summer", "winter")])


class Endpoint(TariffEntity, NumberEntity):
    _attr_native_unit_of_measurement = "kW"
    _attr_native_step = 0.1
    _attr_mode = NumberMode.SLIDER
    _attr_entity_category = EntityCategory.CONFIG

    @property
    def native_min_value(self):
        return 2.5 if self.translation_key == "summer" else self.entry.options["summer"]

    @property
    def native_max_value(self):
        return 22 if self.translation_key == "winter" else self.entry.options["winter"]

    @property
    def native_value(self):
        return self.entry.options[self.translation_key]

    async def async_set_native_value(self, value):
        if not self.native_min_value <= value <= self.native_max_value:
            raise ServiceValidationError(
                "Summer minimum must not exceed winter maximum"
            )
        self.hass.config_entries.async_update_entry(
            self.entry,
            options={**self.entry.options, self.translation_key: round(value, 1)},
        )
