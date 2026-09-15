# Lab 5 Setup Notes

## 1. Install dependencies
Use `py` since that's the interpreter with your packages (per Lab 4):
```
py -m pip install dash plotly paho-mqtt
```
(You already have `paho-mqtt` from Lab 4, so this mainly adds `dash` and `plotly`.)

## 2. Config
`dash_dashboard.py` is already set to your working Lab 4 topic:
`esp32/GROUP_27/data`. No changes needed if your ESP32 is still publishing there.

## 3. Run it
```
py dash_dashboard.py
```
Then open `http://127.0.0.1:8050`.

**Important:** run this in a separate terminal from `mqtt_server.py` (Lab 4), or
close Lab 4's server first. Both scripts open their own MQTT subscription to the
same topic and use different ports (5000 vs 8050), so they can technically run
side by side without conflicting with each other or with the ESP32 — Mosquitto
supports multiple subscribers on the same topic.

## 4. What you'll see
Four dark-themed line charts (temperature, humidity, light, distance) that
redraw every 2 seconds, plus a status line showing MQTT connection state and
any JSON parse errors. The x-axis is wall-clock time (`HH:MM:SS`), and only
the last 30 readings are kept on screen — older points scroll off, which is
what "real-time" streaming means in this context (as opposed to storing full
history, which Lab 6 could add if you want a database).

## 5. Note on the distance sensor
If `distance` keeps showing `-1` (as it did in your Lab 4 screenshot), that'll
show up as a flat line at -1 on the distance graph, which is worth explaining
in your report rather than treating as a dashboard bug — it traces back to the
ultrasonic sensor readings themselves, not to Flask, MQTT, or Dash.

## 6. What to screenshot for your report
1. All four live graphs updating in the browser.
2. Terminal showing `[MQTT] Connected...` and the Dash dev server startup.
3. A couple of consecutive refreshes to show the data actually moving
   (single screenshot of a static-looking graph won't demonstrate "real-time").

## 7. Report answers (Lab 5 prompts)
- **Data flow:** ESP32 reads sensors -> publishes JSON to the MQTT topic ->
  Mosquitto broker routes it to any subscriber -> this script's `on_message`
  callback parses the JSON and appends each value to a `deque` (a fixed-length
  list that auto-drops the oldest entry once full) -> every 2 seconds, Dash's
  `dcc.Interval` component fires the `update_graphs` callback, which rebuilds
  the four Plotly figures from whatever's currently in the deques -> the
  browser re-renders those figures without a full page reload.
- **Why `deque(maxlen=...)` instead of a plain list:** it caps memory use and
  keeps the graph readable — an unbounded list would make old data scroll the
  x-axis into unreadable clutter over a long session.
