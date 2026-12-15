# Belgium Capacity Tariff

A Home Assistant integration for households in Flanders. It calculates a grid
import limit for flexible loads such as EV charging using the monthly peak
reported by a digital meter. The integration does not control appliances.

## Install and configure

1. Copy `custom_components/belgium_capacity_tariff` into the
   `custom_components` folder in your Home Assistant configuration directory.
   Restart Home Assistant. Tested with Core 2026.10.4.
2. Open **Settings → Devices & services → Add integration** and search for
   **Belgium Capacity Tariff**.
3. Select the P1 sensor for maximum demand **this month** in W or kW.
   Instantaneous power and current quarter-hour demand give incorrect results.
4. Choose summer and winter limits, set the safety margin and save.
   Setting both sliders to the same value gives a fixed seasonal target.

The device exposes both sliders and three sensors. The monthly target includes
all twelve values in its `monthly_targets` attribute in watts. The planned
annual average is the arithmetic mean of those targets in kW, not a bill estimate.

## How the limit works

The seasonal weights from January through December are 100, 100, 50, 30, 15,
0, 0, 0, 15, 30, 80 and 100 percent of the difference between the two sliders.
Targets round to the nearest 100 W. This is a suggested charging schedule,
not a tariff rule.

With defaults of 2.5 and 5.6 kW, July starts at 2,500 W. If the monthly peak
reaches 4,200 W, the recommendation rises to 3,900 W after the 300 W margin.
The winter maximum sets the highest seasonal target. Grid maximum power
can exceed it in any month. A 9,500 W peak with a 300 W margin raises the
recommendation to 9,200 W. Keep any hard import cap in EVCC.

At local midnight on the first of the month, the integration ignores readings
last changed in earlier months. Missing or invalid readings fall back to the
planned target. A meter that republishes an old peak as a new reading after
a restart can still affect the limit.

## Using the output

Compare **Grid maximum power** with your existing limit before switching
consumers. For EVCC, use the actual entity ID of this sensor as the input
to your grid circuit's external power limit. Keep the sensor in watts and
retain independent circuit limits. The recommendation cannot guarantee a
quarter-hour peak or stop uncontrolled household loads.

Example Home Assistant Markdown card for an English installation (adjust the
entity ID if needed):

```jinja
{% set plan = state_attr('sensor.belgium_capacity_tariff_monthly_target', 'monthly_targets') or {} %}
{% for month, watts in plan.items() %}
**{{ month | title }}** {{ watts / 1000 }} kW
{% endfor %}
```

## Development

Use Python 3.14 in a virtual environment.

```sh
python -m pip install -r requirements-dev.txt
ruff check .
ruff format --check .
python -m pytest -q
```
