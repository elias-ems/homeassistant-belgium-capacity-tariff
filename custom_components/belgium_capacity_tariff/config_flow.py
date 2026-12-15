"""Select a meter and preview the year before saving."""

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.selector import (
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
)

from . import DOMAIN
from .calculator import MONTHS, plan


def slider(low, high, step, unit):
    return NumberSelector(
        NumberSelectorConfig(min=low, max=high, step=step, unit_of_measurement=unit)
    )


class Settings:
    async def form(self, step, user_input):
        errors = {}
        defaults = self.config_entry.options if step == "init" else {}
        if user_input is not None:
            defaults = user_input
            source = self.hass.states.get(user_input["source"])
            entity = er.async_get(self.hass).async_get(user_input["source"])
            if (
                (entity and entity.platform == DOMAIN)
                or not source
                or source.attributes.get("unit_of_measurement")
                not in (
                    "W",
                    "kW",
                )
            ):
                errors["source"] = "unit"
            elif user_input["summer"] > user_input["winter"]:
                errors["base"] = "order"
            else:
                self.pending = {
                    **user_input,
                    "summer": round(user_input["summer"], 1),
                    "winter": round(user_input["winter"], 1),
                    "margin": int(user_input["margin"]),
                }
                return await self.async_step_preview()
        schema = vol.Schema(
            {
                vol.Required("source"): EntitySelector(
                    EntitySelectorConfig(domain="sensor")
                ),
                vol.Required("summer", default=2.5): slider(2.5, 22, 0.1, "kW"),
                vol.Required("winter", default=5.6): slider(2.5, 22, 0.1, "kW"),
                vol.Required("margin", default=300): slider(0, 1000, 50, "W"),
            }
        )
        return self.async_show_form(
            step_id=step,
            data_schema=self.add_suggested_values_to_schema(schema, defaults),
            errors=errors,
            last_step=False,
        )

    async def async_step_preview(self, user_input=None):
        if user_input is not None:
            if isinstance(self, config_entries.OptionsFlow):
                return self.async_create_entry(title="", data=self.pending)
            return self.async_create_entry(
                title="Belgium Capacity Tariff", data={}, options=self.pending
            )
        targets = plan(self.pending["summer"], self.pending["winter"])
        values = {
            key: f"{value / 1000:.1f}"
            for key, value in zip(MONTHS, targets, strict=True)
        }
        values["average"] = f"{sum(targets) / 12000:.2f}"
        return self.async_show_form(
            step_id="preview",
            data_schema=vol.Schema({}),
            description_placeholders=values,
            last_step=True,
        )


class ConfigFlow(Settings, config_entries.ConfigFlow, domain=DOMAIN):
    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        return await self.form("user", user_input)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return OptionsFlow()


class OptionsFlow(Settings, config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        return await self.form("init", user_input)
