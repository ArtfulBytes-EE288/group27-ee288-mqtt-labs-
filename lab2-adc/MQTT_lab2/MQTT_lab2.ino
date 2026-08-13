#include <WiFi.h>
#include <PubSubClient.h>
#include "DHT.h"

#define DHTPIN 4
#define DHTTYPE DHT11
DHT dht(DHTPIN, DHTTYPE);

// Wi-Fi Credentials
const char* ssid ="" ;  // Enter your network credentials
const char* password = "";

// MQTT Broker IP
const char* mqtt_server = ""; // Your PC's LAN IP

WiFiClient espClient;
PubSubClient client(espClient);

void setup_wifi() {
  delay(100);
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("WiFi connected");
  Serial.println("Connected to WiFi SSID: " + WiFi.SSID());
  Serial.println("ESP32 IP address: " + WiFi.localIP().toString());
}

void reconnectMQTT() {
  while (!client.connected()) {
    String clientId = "ESP32Client-";
    clientId += String(random(0xffff), HEX);
    if (client.connect(clientId.c_str())) {
      Serial.println("Connected to MQTT");
    } else {
      Serial.print("MQTT connect failed, rc=");
      Serial.print(client.state());
      Serial.println(" retrying in 2s");
      delay(2000);
    }
  }
}

void setup() {
  Serial.begin(115200);
  dht.begin();
  setup_wifi();
  client.setServer(mqtt_server, 1883);
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    setup_wifi();
  }

  if (!client.connected()) {
    reconnectMQTT();
  }
  client.loop();  // <-- keeps the MQTT connection alive

  float temp = dht.readTemperature();
  float hum = dht.readHumidity();

  if (isnan(temp) || isnan(hum)) {
    Serial.println("Failed to read from DHT sensor, skipping this cycle");
    delay(5000);
    return;
  }

  char tempStr[10], humStr[10];
  dtostrf(temp, 1, 2, tempStr);
  dtostrf(hum, 1, 2, humStr);

  client.publish("esp32/sensors/temperature", tempStr);
  client.publish("esp32/sensors/humidity", humStr);

  Serial.println("Published to MQTT");
  delay(5000);
}