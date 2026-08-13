# Lab 4 Setup Notes

## 1. Install dependencies
```bash
pip install flask paho-mqtt
```

## 2. Edit the config in `mqtt_server.py`
- `MQTT_TOPIC` — set this to the exact topic your ESP32 is publishing to in your
  Lab 3 sketch (e.g. `esp32/<your_student_id>/data`). It must match exactly,
  including case.
- `MQTT_BROKER` — leave as `"localhost"` since Mosquitto runs on the same PC.

## 3. Confirm Mosquitto is running
- Windows: run `mosquitto` (or `mosquitto -v` for verbose logs) in a terminal,
  or check it's running as a service.
- Re-check with `mosquitto_sub -h localhost -t "#" -v` in a second terminal —
  you should see your ESP32's messages appear there before you even touch Flask.
  This isolates "broker problem" from "Flask problem."

## 4. Run the Arduino sketch from MQTT_lab3


## 5. Run the server
```bash
python mqtt_server.py
```
Then open `http://localhost:5000` in a browser. It should show live-updating
values every ~2 seconds, and the terminal will log each MQTT message received.

## 6. Known gotchas (from your setup)

- **Broker IP changes:** if you switch between hotspot and other networks,
  re-run `ipconfig` and update `mqtt_server` (from the ESP32 sketch) — this
  script uses `localhost` so it's unaffected, but the ESP32 sketch itself needs
  the current IP of this PC.
- **Firewall:** if messages aren't arriving, re-check the `New-NetFirewallRule`
  for port 1883 is still active — firewall rules can get reset by Windows updates.
- **paho-mqtt version:** this script auto-detects whether you have paho-mqtt
  v1.x or v2.x installed (the `Client()` constructor changed between versions),
  so you shouldn't hit the common `TypeError: __init__() missing 1 required
  positional argument: 'callback_api_version'` error.

## 7. What to screenshot for your report
1. Terminal showing `[MQTT] Connected...` and incoming message logs.
2. Browser at `http://localhost:5000` showing live sensor values.
3. Browser at `http://localhost:5000/data` showing the raw JSON API response.

## 8. Report answers (Lab 4 prompts)
- **How `on_message()` works:** every time Mosquitto delivers a message on
  a subscribed topic, paho-mqtt calls `on_message(client, userdata, msg)` on
  its background thread. `msg.payload` is raw bytes, so it's decoded to a
  string and parsed as JSON. The parsed dict is written into a shared `state`
  object that the Flask routes read from — Flask itself never talks to MQTT
  directly, it just reads whatever the MQTT thread last wrote.
- **Improvements made over the base manual script:** added `try/except` around
  JSON parsing (bad packets no longer crash silently), added connection status
  and last-updated timestamp, replaced the raw-dict return (which doesn't
  actually render in a browser) with `jsonify`/an HTML template, and enabled
  auto-reconnect via `reconnect_delay_set`.
