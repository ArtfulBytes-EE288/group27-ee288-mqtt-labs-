"""
EE 288 - Lab Session 4: Flask Web Server and MQTT Data Subscription
---------------------------------------------------------------------
Subscribes to the ESP32's MQTT topic (same broker/topic you used in Lab 3)
and serves the latest sensor reading as a live-updating web page + JSON API.

Run:
    python mqtt_server.py
Then open:
    http://localhost:5000        (dashboard)
    http://localhost:5000/data   (raw JSON API)
"""

from flask import Flask, jsonify, render_template_string
import paho.mqtt.client as mqtt
import json
import time
import datetime

# ----------------------------------------------------------------------
# CONFIG - edit these two lines to match your Lab 3 setup
# ----------------------------------------------------------------------
MQTT_BROKER = "localhost"                  # Mosquitto is running on this PC
MQTT_PORT = 1883
MQTT_TOPIC = "esp32/12345678/data"         # <-- replace with YOUR student ID topic from Lab 3
FLASK_PORT = 5000

# ----------------------------------------------------------------------
# Shared state (updated by the MQTT thread, read by the Flask thread)
# ----------------------------------------------------------------------
state = {
    "connected": False,
    "last_payload_raw": None,
    "last_error": None,
    "last_updated": None,
    "sensor_data": {}
}


# ----------------------------------------------------------------------
# MQTT callbacks
# ----------------------------------------------------------------------
def on_connect(client, userdata, flags, reason_code, properties=None):
    # Works for both paho-mqtt v1 (rc: int) and v2 (reason_code object) callback APIs
    ok = (reason_code == 0)
    state["connected"] = ok
    if ok:
        print(f"[MQTT] Connected to {MQTT_BROKER}:{MQTT_PORT}, subscribing to '{MQTT_TOPIC}'")
        client.subscribe(MQTT_TOPIC)
    else:
        print(f"[MQTT] Connection failed, reason_code={reason_code}")


def on_disconnect(client, userdata, *args):
    state["connected"] = False
    print("[MQTT] Disconnected - paho will auto-reconnect")


def on_message(client, userdata, msg):
    payload = msg.payload.decode(errors="replace")
    state["last_payload_raw"] = payload
    try:
        state["sensor_data"] = json.loads(payload)
        state["last_error"] = None
        state["last_updated"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[MQTT] {msg.topic} -> {payload}")
    except json.JSONDecodeError:
        state["last_error"] = f"Invalid JSON received: {payload!r}"
        print(f"[MQTT] {state['last_error']}")


# ----------------------------------------------------------------------
# MQTT client setup
# ----------------------------------------------------------------------
try:
    # paho-mqtt >= 2.0
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
except AttributeError:
    # paho-mqtt 1.x fallback
    client = mqtt.Client()

client.on_connect = on_connect
client.on_disconnect = on_disconnect
client.on_message = on_message
client.reconnect_delay_set(min_delay=1, max_delay=30)

try:
    client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
except Exception as e:
    print(f"[MQTT] Initial connect failed: {e}")
    print("[MQTT] Check that Mosquitto is running and the firewall rule for port 1883 is active.")

client.loop_start()  # background thread handles the MQTT network loop + reconnects


# ----------------------------------------------------------------------
# Flask app
# ----------------------------------------------------------------------
app = Flask(__name__)

PAGE_TEMPLATE = """
<!doctype html>
<html>
<head>
  <title>ESP32 Sensor Dashboard - Lab 4</title>
  <meta charset="utf-8">
  <style>
    body { font-family: Arial, sans-serif; background:#0f172a; color:#e2e8f0; padding:2rem; }
    h1 { color:#38bdf8; }
    .status { font-weight:bold; }
    .ok { color:#4ade80; }
    .bad { color:#f87171; }
    table { border-collapse: collapse; margin-top:1rem; }
    td, th { border:1px solid #334155; padding:0.5rem 1rem; text-align:left; }
    th { background:#1e293b; }
    .meta { color:#94a3b8; margin-top:1rem; font-size:0.9rem; }
    code { background:#1e293b; padding:2px 6px; border-radius:4px; }
  </style>
  <script>
    async function refresh() {
      try {
        const res = await fetch('/data');
        const json = await res.json();
        document.getElementById('raw').textContent = JSON.stringify(json, null, 2);
      } catch (e) { console.error(e); }
      setTimeout(refresh, 2000);
    }
    window.onload = refresh;
  </script>
</head>
<body>
  <h1>ESP32 Real-Time Sensor Dashboard (Lab 4)</h1>
  <p>Broker: <code>{{broker}}:{{port}}</code> &nbsp; Topic: <code>{{topic}}</code></p>
  <p class="status">MQTT status:
    {% if connected %}<span class="ok">CONNECTED</span>{% else %}<span class="bad">DISCONNECTED</span>{% endif %}
  </p>

  <table>
    <tr><th>Field</th><th>Value</th></tr>
    {% for k, v in sensor_data.items() %}
    <tr><td>{{k}}</td><td>{{v}}</td></tr>
    {% endfor %}
  </table>

  <p class="meta">Last updated: {{last_updated or "no data received yet"}}</p>
  {% if last_error %}<p class="bad">Last error: {{last_error}}</p>{% endif %}

  <h3>Raw JSON (auto-refreshing)</h3>
  <pre id="raw">{{sensor_data}}</pre>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(
        PAGE_TEMPLATE,
        broker=MQTT_BROKER,
        port=MQTT_PORT,
        topic=MQTT_TOPIC,
        connected=state["connected"],
        sensor_data=state["sensor_data"],
        last_updated=state["last_updated"],
        last_error=state["last_error"],
    )


@app.route("/data")
def data():
    return jsonify({
        "connected": state["connected"],
        "last_updated": state["last_updated"],
        "sensor_data": state["sensor_data"],
        "last_error": state["last_error"],
    })


if __name__ == "__main__":
    # debug=True is fine here since this is a local lab server, not deployed anywhere
    app.run(debug=True, port=FLASK_PORT, use_reloader=False)
    # use_reloader=False avoids starting the MQTT client twice, which Flask's
    # auto-reloader would otherwise do by spawning a second process
