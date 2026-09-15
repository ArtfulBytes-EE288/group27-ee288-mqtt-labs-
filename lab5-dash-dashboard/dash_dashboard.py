"""
EE 288 - Lab Session 5: Real-Time Sensor Dashboard Using Plotly/Dash
----------------------------------------------------------------------
Subscribes to the same MQTT topic as Lab 4 and plots temperature, humidity,
light, and distance as live-updating line charts.

Run:
    py dash_dashboard.py
Then open:
    http://127.0.0.1:8050
"""

import dash
from dash import dcc, html
from dash.dependencies import Input, Output
import plotly.graph_objs as go
import paho.mqtt.client as mqtt
import json
import datetime
from collections import deque

# ----------------------------------------------------------------------
# CONFIG - same broker/topic as Lab 4
# ----------------------------------------------------------------------
MQTT_BROKER = "localhost"
MQTT_PORT = 1883
MQTT_TOPIC = "esp32/GROUP_27/data"   # matches your working Lab 4 topic
MAX_POINTS = 30                       # how many points to keep on screen
UPDATE_INTERVAL_MS = 2000             # how often the graph redraws

# ----------------------------------------------------------------------
# Shared state - deques auto-drop oldest values once maxlen is hit
# ----------------------------------------------------------------------
temperature_data = deque(maxlen=MAX_POINTS)
humidity_data = deque(maxlen=MAX_POINTS)
light_data = deque(maxlen=MAX_POINTS)
distance_data = deque(maxlen=MAX_POINTS)
time_data = deque(maxlen=MAX_POINTS)

state = {"connected": False, "last_error": None}


# ----------------------------------------------------------------------
# MQTT callbacks (same compatible pattern as mqtt_server.py)
# ----------------------------------------------------------------------
def on_connect(client, userdata, flags, reason_code, properties=None):
    ok = (reason_code == 0)
    state["connected"] = ok
    if ok:
        print(f"[MQTT] Connected, subscribing to '{MQTT_TOPIC}'")
        client.subscribe(MQTT_TOPIC)
    else:
        print(f"[MQTT] Connection failed, reason_code={reason_code}")


def on_disconnect(client, userdata, *args):
    state["connected"] = False
    print("[MQTT] Disconnected - paho will auto-reconnect")


def on_message(client, userdata, msg):
    payload = msg.payload.decode(errors="replace")
    try:
        data = json.loads(payload)
        temperature_data.append(data.get("temperature"))
        humidity_data.append(data.get("humidity"))
        light_data.append(data.get("light"))
        distance_data.append(data.get("distance"))
        time_data.append(datetime.datetime.now().strftime("%H:%M:%S"))
        state["last_error"] = None
    except json.JSONDecodeError:
        state["last_error"] = f"Invalid JSON received: {payload!r}"
        print(f"[MQTT] {state['last_error']}")


try:
    mqtt_client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
except AttributeError:
    mqtt_client = mqtt.Client()

mqtt_client.on_connect = on_connect
mqtt_client.on_disconnect = on_disconnect
mqtt_client.on_message = on_message
mqtt_client.reconnect_delay_set(min_delay=1, max_delay=30)

try:
    mqtt_client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
except Exception as e:
    print(f"[MQTT] Initial connect failed: {e}")

mqtt_client.loop_start()


# ----------------------------------------------------------------------
# Dash app
# ----------------------------------------------------------------------
app = dash.Dash(__name__)
app.title = "ESP32 Real-Time Sensor Dashboard - Lab 5"

app.layout = html.Div(
    style={"backgroundColor": "#0f172a", "color": "#e2e8f0", "padding": "2rem", "fontFamily": "Arial"},
    children=[
        html.H2("ESP32 Real-Time Sensor Dashboard (Lab 5)"),
        html.P(id="status-line"),
        dcc.Interval(id="interval-component", interval=UPDATE_INTERVAL_MS, n_intervals=0),
        dcc.Graph(id="temp-graph"),
        dcc.Graph(id="humidity-graph"),
        dcc.Graph(id="light-graph"),
        dcc.Graph(id="distance-graph"),
    ],
)


def make_figure(y_values, x_values, title, y_title, line_color):
    fig = go.Figure(data=[go.Scatter(
        y=list(y_values), x=list(x_values), mode="lines+markers",
        line=dict(color=line_color),
    )])
    fig.update_layout(
        title=title,
        xaxis_title="Time",
        yaxis_title=y_title,
        template="plotly_dark",
        margin=dict(l=40, r=20, t=40, b=40),
        height=280,
    )
    return fig


@app.callback(
    [
        Output("temp-graph", "figure"),
        Output("humidity-graph", "figure"),
        Output("light-graph", "figure"),
        Output("distance-graph", "figure"),
        Output("status-line", "children"),
    ],
    [Input("interval-component", "n_intervals")],
)
def update_graphs(n):
    fig1 = make_figure(temperature_data, time_data, "Temperature (\u00b0C)", "\u00b0C", "#f97316")
    fig2 = make_figure(humidity_data, time_data, "Humidity (%)", "%", "#38bdf8")
    fig3 = make_figure(light_data, time_data, "Light Intensity (raw ADC)", "ADC value", "#facc15")
    fig4 = make_figure(distance_data, time_data, "Distance (cm)", "cm", "#4ade80")

    status = f"MQTT status: {'CONNECTED' if state['connected'] else 'DISCONNECTED'}"
    if state["last_error"]:
        status += f" | last error: {state['last_error']}"

    return fig1, fig2, fig3, fig4, status


if __name__ == "__main__":
    app.run(debug=True, port=8050, use_reloader=False)
    # use_reloader=False avoids Dash's debug reloader starting a second MQTT client
