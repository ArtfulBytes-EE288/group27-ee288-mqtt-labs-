# EE 288 — Electrical Measurement and Instrumentation
## Sensor-to-Cloud IoT Pipeline
**Group 27 — Artful Bytes**

A full pipeline from ESP32 sensor readings through MQTT to a live browser
dashboard, built across six lab sessions.

```
[DHT11 / LDR / HC-SR04 sensors]
        |
[ESP32 DEV KIT V1]
        |  Wi-Fi, JSON payload
[Mosquitto MQTT broker, local]
        |  publish/subscribe
[Python: paho-mqtt subscriber]
        |
[Flask (Lab 4) --> Dash/Plotly (Labs 5-6)]
        |
[Live browser dashboard]
```

## Repository structure

| Folder | Contents |
|---|---|
| `lab1-sensors/` | ESP32 + sensor interfacing, ADC basics |
| `lab2-adc/` | Digital measurement and ADC resolution |
| `lab3-mqtt-publish/` | Mosquitto setup, ESP32 MQTT publishing |
| `lab4-flask-mqtt/` | Flask server subscribing to MQTT, web endpoint |
| `lab5-dash-dashboard/` | Live-updating Plotly/Dash line charts |
| `lab6-final-integration/` | Final dashboard: temperature gauge, light bulb visual, live reading log |
| `docs/WALKTHROUGH.md` | Full narrative: lab-by-lab summary, debugging lessons, improvements |

Each lab folder has its own `SETUP.md` (or `README.md` for Labs 1–3) with
exact run instructions.

## Quick start (Lab 6 — final dashboard)

```bash
py -m pip install flask dash plotly paho-mqtt
py lab6-final-integration/lab6_dashboard.py
```
Then open `http://127.0.0.1:8050`.

You'll need a local Mosquitto broker running with your ESP32 publishing to the
topic configured in the script (`esp32/GROUP_27/data` by default) — see
`lab3-mqtt-publish/` and `docs/WALKTHROUGH.md` for the broker setup this
depends on.

## Tech stack

- **Hardware:** ESP32 DEV KIT V1, DHT11, LDR, HC-SR04 ultrasonic sensor
- **Firmware:** Arduino IDE, ArduinoJson, PubSubClient
- **Broker:** Mosquitto (local)
- **Backend:** Python, Flask, paho-mqtt
- **Dashboard:** Dash / Plotly

## Team

Group 27 — Artful Bytes, EE 288, KNUST

## Full writeup

See [`docs/WALKTHROUGH.md`](docs/WALKTHROUGH.md) for the complete lab-by-lab
walkthrough, debugging lessons learned, and future improvements.
