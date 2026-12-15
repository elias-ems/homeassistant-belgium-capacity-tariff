"""Grid import recommendation and plan."""

from math import isfinite

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import callback
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_change,
)
from homeassistant.util import dt

from . import TariffEntity
from .calculator import MONTHS, limit, plan


def peak_watts(state, now):
    if state is None or state.attributes.get("restored"):
        return 0
    changed = dt.as_local(state.last_changed)
    if (changed.year, changed.month) != (now.year, now.month):
        return 0
    factor = {"W": 1, "kW": 1000}.get(state.attributes.get("unit_of_measurement"))
    try:
        value = float(state.state)
    except ValueError:
        return 0
    return (
        int(value * factor) if factor and isfinite(value * factor) and value > 0 else 0
    )


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(
        [
            Power(entry, key)
            for key in ("grid_maximum_power", "monthly_target", "annual_average")
        ]
    )


class Power(TariffEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.POWER

    @property
    def native_unit_of_measurement(self):
        return "kW" if self.translation_key == "annual_average" else "W"

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self._subscribe()
        self.async_on_remove(lambda: self._unsubscribe())

        @callback
        def midnight(now):
            self.async_write_ha_state()

        self.async_on_remove(
            async_track_time_change(self.hass, midnight, hour=0, minute=0, second=0)
        )

    @callback
    def _subscribe(self):
        @callback
        def refresh(event):
            self.async_write_ha_state()

        self._unsubscribe = async_track_state_change_event(
            self.hass, [self.entry.options["source"]], refresh
        )

    async def _updated(self, hass, entry):
        self._unsubscribe()
        self._subscribe()
        await super()._updated(hass, entry)

    @property
    def targets(self):
        options = self.entry.options
        return plan(options["summer"], options["winter"])

    @property
    def extra_state_attributes(self):
        if self.translation_key == "monthly_target":
            return {"monthly_targets": dict(zip(MONTHS, self.targets, strict=True))}
        return None

    @property
    def native_value(self):
        options = self.entry.options
        if self.translation_key == "annual_average":
            return round(sum(self.targets) / 12000, 3)
        now = dt.now()
        target = self.targets[now.month - 1]
        if self.translation_key == "monthly_target":
            return target
        peak = peak_watts(self.hass.states.get(options["source"]), now)
        return limit(target, round(options["winter"] * 1000), peak, options["margin"])
