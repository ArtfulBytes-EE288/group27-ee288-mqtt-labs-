# Lab 6 Setup Notes

## 1. Dependencies
No new installs needed — `dash_table` is bundled inside `dash` itself (Dash 4.x
merged it into core), so if Lab 5's `pip install dash plotly paho-mqtt` worked,
you're already set.

## 2. Run it
```
py lab6_dashboard.py
```
Then open `http://127.0.0.1:8050`.

As before, this uses `esp32/GROUP_27/data` and the same MQTT setup pattern as
Labs 4–5. Only run one dashboard script at a time to avoid a cluttered demo
(Lab 4's `mqtt_server.py`, Lab 5's `dash_dashboard.py`, and this one can all
technically subscribe simultaneously, but for the actual live demo, run just
this one — it supersedes Lab 5 by including everything Lab 5 had plus more).

## 3. What's new vs. Lab 5
- **Temperature gauge** instead of a line chart — color bands (blue/green/red)
  make "is it hot right now" readable at a glance without reading axis labels,
  which is a better fit for a live demo audience than a scrolling line.
- **Reading log table** — every message received gets a timestamped row, newest
  first, paginated 10 at a time. This directly answers the report prompt about
  disconnections/latency: gaps in the timestamp column are visible evidence of
  dropped messages or MQTT stalls, without needing to scroll back through
  terminal logs.
- **Message counter** in the status line — a simple sanity check that data is
  actually flowing, useful during the live demo if a screen share makes the
  graphs hard to read at a glance.

## 4. Tuning the gauge for your demo
The color bands assume a typical indoor lab range:
- Below 15°C: blue ("cold" — unlikely indoors, but there for completeness)
- 15–28°C: green ("comfortable")
- Above 28°C: red ("hot")

If your lab runs consistently warm (e.g. near equipment, or Ghana ambient temps
push your baseline higher), you may want to shift the green band up — e.g.
20–32°C — so the gauge doesn't sit permanently in the red during a normal demo.
Edit `TEMP_BANDS` near the top of the script.

## 5. Calibrating the light bulb visual
The bulb dims/glows based on `light_data`, normalized between `LIGHT_MIN` and
`LIGHT_MAX` near the top of the script. Two things to check before your demo:

1. **Direction check.** Cover the LDR completely, then shine a phone flashlight
   on it. If the bulb visually *dims* when you shine light on it (backwards),
   flip `LIGHT_HIGHER_IS_BRIGHTER` to `False`.
2. **Range calibration.** Your Lab 4 screenshot showed light readings around
   3100-3500 — a narrow band well inside the placeholder `LIGHT_MIN=500,
   LIGHT_MAX=4095` range, which means the bulb may look near-constant instead
   of visibly responding. For a good demo, actually measure your room's dark
   and bright extremes (cover completely for min, flashlight for max) and set
   `LIGHT_MIN`/`LIGHT_MAX` to those real values so the bulb's full dim-to-bright
   range corresponds to conditions you can actually create live.

## 6. Demo day checklist (per the manual's requirements)
1. ESP32 powered on with all 4 sensors connected, publishing over MQTT
2. This script running, terminal visible to show `[MQTT] Connected...` and
   message logs
3. Browser open on the dashboard, actively updating
4. Be ready to walk through: how a sensor reading becomes an MQTT message,
   how the Python side subscribes and parses it, and how Dash turns that into
   the gauge/graphs/table on screen
