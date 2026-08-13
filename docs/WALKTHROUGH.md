# EE 288 — Electrical Measurement and Instrumentation
## Full System Walkthrough: Sensor-to-Cloud Pipeline (Labs 1–6)
**Group 27**

---

## 1. Overview

Across six lab sessions, this project built a complete IoT pipeline from raw
sensor readings on an ESP32 through to a live, browser-based dashboard:

```
[DHT11 / LDR / HC-SR04 sensors]
        |  (analog + digital reads)
[ESP32 DEV KIT V1]
        |  (Wi-Fi, JSON payload)
[Mosquitto MQTT broker, local]
        |  (publish/subscribe)
[Python: paho-mqtt subscriber]
        |
[Flask (Lab 4) --> Dash/Plotly (Labs 5-6)]
        |
[Live browser dashboard]
```

Each lab added one layer of this stack, and Lab 6 integrated all of them into
a single polished system with a thermometer-style gauge, live line charts, and
a timestamped reading log.

---

## 2. Lab-by-Lab Walkthrough

### Lab 1 — Introduction to Sensors and ADC with ESP32
Interfaced the DHT11 (digital temp/humidity), LDR (analog light, via voltage
divider), and HC-SR04 ultrasonic sensor directly with the ESP32, reading raw
values over Serial. This established the baseline: understanding the ESP32's
12-bit ADC (0–4095 counts over 0–3.3V) and the timing-based mechanism behind
ultrasonic distance measurement (`pulseIn` on the echo pin, converted via the
speed of sound).

**Key output:** confirmed sensor wiring and raw readings before adding any
networking complexity.

### Lab 2 — Digital Measurement and ADC
Extended Lab 1 into a more deliberate treatment of ADC resolution and sampling,
processing LDR and DHT11 readings together and reasoning about what the raw
ADC counts actually represent physically.

### Lab 3 — Publishing Sensor Data to MQTT Broker
Introduced the publish-subscribe model: installed and configured Mosquitto
locally, then had the ESP32 publish sensor readings as a JSON payload to a
structured topic (`esp32/GROUP_27/data`). This is where the pipeline stopped
being "read values to Serial" and became "broadcast values to any subscriber."

**Key configuration:** `listener 1883 0.0.0.0` and `allow_anonymous true` in
`mosquitto.conf`, plus a permanent Windows Firewall inbound rule for TCP 1883,
to allow the ESP32 to reach the broker across the local network.

### Lab 4 — Flask Web Server and MQTT Data Subscription
Built a Python subscriber using `paho-mqtt`, wired into a Flask web server so
the latest sensor reading could be viewed in a browser instead of only a
terminal. This is also where the first real debugging round happened — see
Section 3.

### Lab 5 — Real-Time Dashboard Using Plotly/Dash
Replaced the single-snapshot Flask page with a Dash app plotting temperature,
humidity, light, and distance as live-updating line charts, refreshed on a
`dcc.Interval` timer. Data was kept in bounded `deque`s so the graphs stayed
readable over a long session instead of growing unbounded.

### Lab 6 — Full System Integration
Combined everything into one final dashboard:
- A **thermometer-style gauge** for temperature (color-banded blue/green/red)
  instead of a line chart, for at-a-glance readability during a live demo
- A **timestamped reading log** table, giving a visible audit trail of every
  message received — directly useful for spotting dropped messages or MQTT
  stalls without digging through terminal scrollback
- Retained the Lab 5 line charts for humidity, light, and distance

---

## 3. Key Debugging & Lessons Learned

These are the non-obvious issues that came up along the way — worth keeping
in the report since they're exactly the kind of practical trouble a grader
expects a real IoT project to have hit.

**Windows Python PATH conflicts.** Two separate issues surfaced:
- MSYS2's `python.exe` (at `C:\msys64\ucrt64\bin\`) shadowed the real Python
  install on PATH, so `python` resolved to an environment with no `pip` at
  all. Fix: use the `py` launcher instead of `python` for every command
  (`py -m pip install ...`, `py script.py`), since `py` correctly resolves to
  the real Python 3.14 install regardless of what else is on PATH.
- Even after that, packages installed via bare `pip` sometimes landed in a
  different interpreter than the one `python` pointed to. The reliable fix is
  always installing via `python -m pip install ...` (or `py -m pip install
  ...`) rather than a bare `pip install ...`, so the install always targets
  the exact interpreter that will run the script.

**ESP32 networking constraint.** Campus and hostel Wi-Fi use captive portals
that the ESP32 can't complete (no browser to click "accept"), so a phone
hotspot was the reliable connection method throughout. The trade-off: every
network switch changes the laptop's IP address, requiring an `ipconfig` check
and a corresponding update to `mqtt_server` in the ESP32 sketch each time.

**paho-mqtt version compatibility.** `pip install paho-mqtt` today installs
v2.x, whose `Client()` constructor and callback signatures changed from v1.x
(the version most tutorials and the original lab manual assume). Writing
callbacks with a `reason_code, properties=None` signature and wrapping the
`Client()` constructor in a `try/except AttributeError` fallback made the code
work across both versions without needing to pin a specific one.

**Firewall persistence.** The inbound rule for TCP 1883 occasionally needs
re-verifying (`netstat -an | findstr 1883` should show `0.0.0.0:1883 ...
LISTENING`) — Windows updates or profile changes can reset firewall state.

**Sensor-level vs. pipeline-level faults.** The ultrasonic sensor periodically
returned `-1`. Because the MQTT → Flask → Dash pipeline was already verified
working end-to-end (via `mosquitto_sub -h localhost -t "#" -v` showing correct
JSON arriving independent of Flask/Dash), this was correctly diagnosed as a
`pulseIn` timeout at the sensor/wiring level, not a bug anywhere in the
software stack. This distinction — isolating broker-level, sensor-level, and
application-level faults independently — was one of the more transferable
debugging habits from the project.

---

## 4. Improvements & Future Work

- **Fix the ultrasonic timeout.** The `-1` readings suggest either a wiring
  issue or a missing timeout parameter on `pulseIn()` (which returns `0` on
  timeout by default, worth confirming how that becomes `-1` downstream) —
  worth revisiting rather than treating as expected behavior.
- **Move to a cloud-hosted broker (AWS IoT Core).** The current pipeline only
  works because the broker, subscriber, and browser are all on the same local
  network. Publishing to AWS IoT Core instead of local Mosquitto — an ESP32
  Thing is already provisioned in `eu-north-1` — would let the dashboard be
  hosted publicly (e.g. on Render or Railway) and viewed from anywhere,
  removing the recurring hotspot/IP-reconfiguration friction entirely. This
  is a meaningful jump in complexity (TLS + certificate-based auth instead of
  anonymous local access) but is the clear next step if the project continues
  past this course.
- **Data smoothing.** A rolling average (e.g. over the last 5 readings) on the
  gauge and line charts would reduce sensor noise jitter without hiding real
  trends — a natural extension of the deque-based buffering already in place.
- **Persistent storage.** Currently, all data lives only in memory and is lost
  on restart. Logging to a CSV or lightweight database (SQLite) would let the
  reading log survive restarts and support historical analysis beyond the
  live view.
- **GitHub Pages for documentation.** The repo now hosts code and this
  writeup as static documentation; a live-data version of the dashboard would
  require the cloud-broker migration above, since GitHub Pages can't run the
  Flask/Dash server or reach a local-network broker.

---

## 5. Suggested Repository Structure

```
/lab1-sensors/
/lab2-adc/
/lab3-mqtt-publish/
/lab4-flask-mqtt/
/lab5-dash-dashboard/
/lab6-final-integration/
/docs/            <- this file, screenshots, circuit diagrams
README.md
```
