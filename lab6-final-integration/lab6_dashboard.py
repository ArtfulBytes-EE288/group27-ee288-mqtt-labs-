"""
EE 288 - Lab Session 6: Final Mini Project - Full System Integration
------------------------------------------------------------------------
Builds on the Lab 5 dashboard with two additions:
  1. A thermometer-style gauge for temperature (instead of just a line chart)
  2. A live timestamp log table of every reading received

Run:
    py lab6_dashboard.py
Then open:
    http://127.0.0.1:8050
"""

import dash
from dash import dcc, html, dash_table
from dash.dependencies import Input, Output
import plotly.graph_objs as go
import paho.mqtt.client as mqtt
import json
import datetime
from collections import deque

# ----------------------------------------------------------------------
# CONFIG
# ----------------------------------------------------------------------
MQTT_BROKER = "localhost"
MQTT_PORT = 1883
MQTT_TOPIC = "esp32/GROUP_27/data"
MAX_GRAPH_POINTS = 30
MAX_LOG_ROWS = 50
UPDATE_INTERVAL_MS = 2000

# Gauge color bands - adjust if your lab environment runs consistently
# warmer/cooler than these defaults
TEMP_GAUGE_MIN = 0
TEMP_GAUGE_MAX = 50
TEMP_BANDS = [
    {"range": [0, 15], "color": "#3b82f6"},   # cold - blue
    {"range": [15, 28], "color": "#22c55e"},  # comfortable - green
    {"range": [28, 50], "color": "#ef4444"},  # hot - red
]

# Light bulb visual calibration.
# IMPORTANT: whether a HIGHER ADC value means brighter or dimmer depends on
# which side of the voltage divider your LDR sits on. Default assumes the
# common wiring (LDR between 3.3V and the analog pin, fixed resistor to GND)
# where light UP -> LDR resistance DOWN -> voltage at the pin UP -> ADC UP.
# If your bulb visually inverts from reality (dims when you shine a light on
# the sensor), flip this to False.
LIGHT_HIGHER_IS_BRIGHTER = True

# Calibrate these to your actual sensor's range: cover the LDR completely to
# find a true LIGHT_MIN, then shine a phone flashlight on it for LIGHT_MAX.
# The defaults below are a rough placeholder - readings observed in testing
# clustered around 3100-3500, so the full 0-4095 range may make the bulb look
# perpetually bright until you calibrate.
LIGHT_MIN = 500
LIGHT_MAX = 4095

# ----------------------------------------------------------------------
# Shared state
# ----------------------------------------------------------------------
humidity_data = deque(maxlen=MAX_GRAPH_POINTS)
light_data = deque(maxlen=MAX_GRAPH_POINTS)
distance_data = deque(maxlen=MAX_GRAPH_POINTS)
time_data = deque(maxlen=MAX_GRAPH_POINTS)

latest_temperature = {"value": None}
latest_light = {"value": None}
reading_log = deque(maxlen=MAX_LOG_ROWS)  # most-recent-first list of dict rows

state = {"connected": False, "last_error": None, "message_count": 0}


# ----------------------------------------------------------------------
# MQTT callbacks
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
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        temp = data.get("temperature")
        hum = data.get("humidity")
        light = data.get("light")
        dist = data.get("distance")

        latest_temperature["value"] = temp
        latest_light["value"] = light
        humidity_data.append(hum)
        light_data.append(light)
        distance_data.append(dist)
        time_data.append(datetime.datetime.now().strftime("%H:%M:%S"))

        # log entry - newest first
        reading_log.appendleft({
            "timestamp": ts,
            "temperature": temp,
            "humidity": hum,
            "light": light,
            "distance": dist,
        })

        state["message_count"] += 1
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
app.title = "Artful Bytes (Group 27) - EE288 Dashboard"

app.layout = html.Div(
    style={"backgroundColor": "#0f172a", "color": "#e2e8f0", "padding": "2rem", "fontFamily": "Arial"},
    children=[
        html.H2("ESP32 Sensor Dashboard - Full System Integration (Lab 6)"),
        html.H4("Group 27 \u2014 Artful Bytes", style={"color": "#94a3b8", "fontWeight": "normal",
                                                        "marginTop": "-0.5rem", "marginBottom": "1.5rem"}),
        html.P(id="status-line"),
        dcc.Interval(id="interval-component", interval=UPDATE_INTERVAL_MS, n_intervals=0),

        html.Div(style={"display": "flex", "flexWrap": "wrap", "gap": "1rem"}, children=[
            html.Div(style={"flex": "1", "minWidth": "320px"}, children=[
                dcc.Graph(id="temp-gauge"),
                html.Div(
                    style={"display": "flex", "flexDirection": "column", "alignItems": "center",
                           "marginTop": "1rem", "backgroundColor": "#1e293b", "borderRadius": "12px",
                           "padding": "1.5rem"},
                    children=[
                        html.Div("Light Level", style={"fontWeight": "bold", "marginBottom": "0.75rem"}),
                        html.Div(
                            id="light-bulb",
                            style={
                                "width": "100px", "height": "100px", "borderRadius": "50%",
                                "backgroundColor": "#1e293b", "transition": "all 0.6s ease",
                            },
                        ),
                        html.Div(id="light-readout", style={"marginTop": "0.75rem", "color": "#94a3b8"}),
                    ],
                ),
            ]),
            html.Div(style={"flex": "2", "minWidth": "400px"}, children=[
                dcc.Graph(id="humidity-graph"),
                dcc.Graph(id="light-graph"),
                dcc.Graph(id="distance-graph"),
            ]),
        ]),

        html.H3("Reading Log", style={"marginTop": "2rem"}),
        dash_table.DataTable(
            id="reading-log-table",
            columns=[
                {"name": "Timestamp", "id": "timestamp"},
                {"name": "Temp (\u00b0C)", "id": "temperature"},
                {"name": "Humidity (%)", "id": "humidity"},
                {"name": "Light (ADC)", "id": "light"},
                {"name": "Distance (cm)", "id": "distance"},
            ],
            data=[],
            page_size=10,
            style_table={"overflowX": "auto"},
            style_header={"backgroundColor": "#1e293b", "color": "#e2e8f0", "fontWeight": "bold"},
            style_cell={"backgroundColor": "#0f172a", "color": "#e2e8f0", "border": "1px solid #334155",
                        "padding": "6px 12px"},
        ),
    ],
)


def make_line_figure(y_values, x_values, title, y_title, line_color):
    fig = go.Figure(data=[go.Scatter(
        y=list(y_values), x=list(x_values), mode="lines+markers",
        line=dict(color=line_color),
    )])
    fig.update_layout(
        title=title, xaxis_title="Time", yaxis_title=y_title,
        template="plotly_dark", margin=dict(l=40, r=20, t=40, b=40), height=220,
    )
    return fig


def make_temp_gauge(value):
    display_value = value if value is not None else 0
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=display_value,
        number={"suffix": " \u00b0C"},
        title={"text": "Temperature"},
        gauge={
            "axis": {"range": [TEMP_GAUGE_MIN, TEMP_GAUGE_MAX]},
            "bar": {"color": "#e2e8f0"},
            "steps": TEMP_BANDS,
            "threshold": {
                "line": {"color": "white", "width": 3},
                "thickness": 0.9,
                "value": display_value,
            },
        },
    ))
    fig.update_layout(template="plotly_dark", height=400, margin=dict(l=20, r=20, t=60, b=20))
    return fig


def make_light_visual(raw_value):
    """Turn a raw ADC light reading into a bulb style dict + a readout string.

    brightness is normalized to 0.0 (fully dark) - 1.0 (fully bright) using
    LIGHT_MIN/LIGHT_MAX, then LIGHT_HIGHER_IS_BRIGHTER decides which direction
    the raw ADC value maps to "bright".
    """
    if raw_value is None:
        return (
            {"width": "100px", "height": "100px", "borderRadius": "50%",
             "backgroundColor": "#1e293b", "transition": "all 0.6s ease"},
            "No data yet",
        )

    span = max(LIGHT_MAX - LIGHT_MIN, 1)
    normalized = (raw_value - LIGHT_MIN) / span
    normalized = max(0.0, min(1.0, normalized))  # clamp to 0-1
    brightness = normalized if LIGHT_HIGHER_IS_BRIGHTER else (1.0 - normalized)

    # Interpolate from dim slate-gray (dark) to warm yellow (bright)
    dark_rgb = (30, 41, 59)      # matches #1e293b
    bright_rgb = (253, 224, 71)  # matches #fde047
    r = int(dark_rgb[0] + (bright_rgb[0] - dark_rgb[0]) * brightness)
    g = int(dark_rgb[1] + (bright_rgb[1] - dark_rgb[1]) * brightness)
    b = int(dark_rgb[2] + (bright_rgb[2] - dark_rgb[2]) * brightness)

    glow_radius = int(50 * brightness)
    glow_spread = int(15 * brightness)
    glow_alpha = round(0.75 * brightness, 2)
    opacity = round(0.35 + 0.65 * brightness, 2)  # never fully invisible

    style = {
        "width": "100px", "height": "100px", "borderRadius": "50%",
        "backgroundColor": f"rgb({r},{g},{b})",
        "boxShadow": f"0 0 {glow_radius}px {glow_spread}px rgba({bright_rgb[0]},{bright_rgb[1]},{bright_rgb[2]},{glow_alpha})",
        "opacity": opacity,
        "transition": "all 0.6s ease",
    }
    readout = f"raw ADC: {raw_value}  |  brightness: {int(brightness * 100)}%"
    return style, readout


@app.callback(
    [
        Output("temp-gauge", "figure"),
        Output("humidity-graph", "figure"),
        Output("light-graph", "figure"),
        Output("distance-graph", "figure"),
        Output("light-bulb", "style"),
        Output("light-readout", "children"),
        Output("reading-log-table", "data"),
        Output("status-line", "children"),
    ],
    [Input("interval-component", "n_intervals")],
)
def update_dashboard(n):
    gauge_fig = make_temp_gauge(latest_temperature["value"])
    humidity_fig = make_line_figure(humidity_data, time_data, "Humidity (%)", "%", "#38bdf8")
    light_fig = make_line_figure(light_data, time_data, "Light Intensity (raw ADC)", "ADC value", "#facc15")
    distance_fig = make_line_figure(distance_data, time_data, "Distance (cm)", "cm", "#4ade80")
    bulb_style, bulb_readout = make_light_visual(latest_light["value"])

    status = (f"MQTT status: {'CONNECTED' if state['connected'] else 'DISCONNECTED'} | "
              f"messages received: {state['message_count']}")
    if state["last_error"]:
        status += f" | last error: {state['last_error']}"

    return (gauge_fig, humidity_fig, light_fig, distance_fig,
            bulb_style, bulb_readout, list(reading_log), status)


if __name__ == "__main__":
    app.run(debug=True, port=8050, use_reloader=False)
