from homeassistant.loader import async_get_integration_descriptions
from homeassistant.util import dt
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.belgium_capacity_tariff import DOMAIN
from custom_components.belgium_capacity_tariff.calculator import limit, plan

SOURCE = "sensor.monthly_peak"
OPTIONS = {"source": SOURCE, "summer": 2.5, "winter": 5.6, "margin": 300}


def test_plan():
    targets = plan(2.5, 5.6)
    assert targets == (
        5600,
        5600,
        4100,
        3400,
        3000,
        2500,
        2500,
        2500,
        3000,
        3400,
        5000,
        5600,
    )
    assert sum(targets) == 46200
    assert plan(4, 4) == (4000,) * 12


def test_winter_peak_reuse():
    december = plan(2.5, 5.6)[11]
    assert limit(december, 5620, 250) == 5600
    assert limit(december, 6500, 250) == 6250


async def test_setup(hass, enable_custom_integrations, freezer):
    await hass.config.async_set_time_zone("Europe/Brussels")
    freezer.move_to("2026-07-12 12:00:00")
    hass.states.async_set(SOURCE, "4.2", {"unit_of_measurement": "kW"})
    flow = hass.config_entries.flow
    result = await flow.async_init(DOMAIN, context={"source": "user"})
    fid = result["flow_id"]
    hass.states.async_set("sensor.energy", "2", {"unit_of_measurement": "kWh"})
    invalid = await flow.async_configure(fid, {**OPTIONS, "source": "sensor.energy"})
    assert invalid["errors"] == {"source": "unit"}
    result = await flow.async_configure(fid, {**OPTIONS, "summer": 6})
    assert result["errors"] == {"base": "order"}
    result = await flow.async_configure(fid, OPTIONS)
    assert result["type"] == "create_entry"
    entry = result["result"]
    await hass.async_block_till_done()

    def state(key):
        return next(s for s in hass.states.async_all() if s.entity_id.endswith(key))

    def grid():
        return float(state("grid_maximum_power").state)

    assert grid() == 3900
    assert state("monthly_target").attributes["monthly_targets"]["july"] == 2500
    assert float(state("annual_average").state) == 3.85
    for value, expected in [
        ("9500", 9200),
        ("unknown", 2500),
        ("unavailable", 2500),
        ("0", 2500),
        ("4200", 3900),
    ]:
        hass.states.async_set(SOURCE, value, {"unit_of_measurement": "W"})
        await hass.async_block_till_done()
        assert grid() == expected
    freezer.move_to("2026-07-31 22:00:00")
    async_fire_time_changed(hass, dt.utcnow())
    await hass.async_block_till_done()
    assert grid() == 2500
    await hass.services.async_call(
        "number",
        "set_value",
        {"entity_id": state("summer_minimum").entity_id, "value": 3},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert grid() == 3000
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert grid() == 3000
    options = hass.config_entries.options
    result = await options.async_init(entry.entry_id)
    fid = result["flow_id"]
    hass.states.async_set("sensor.other", "4600", {"unit_of_measurement": "W"})
    result = await options.async_configure(fid, {**OPTIONS, "source": "sensor.other"})
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    assert grid() == 4300
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_integration_discovery(hass, enable_custom_integrations):
    catalog = (await async_get_integration_descriptions(hass))["custom"]
    assert DOMAIN not in catalog["helper"]
    service = catalog["integration"][DOMAIN]
    assert service["integration_type"] == "service"
    assert service["config_flow"]
