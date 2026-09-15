#include <WiFi.h>
#include <PubSubClient.h>
#include "DHT.h"
#include <ArduinoJson.h>

#define DHTPIN 4
#define DHTTYPE DHT11
#define LDR_PIN 34
#define TRIG_PIN 5
#define ECHO_PIN 18

DHT dht(DHTPIN, DHTTYPE);

const char* ssid = "";
const char* password = ""; // Enter your network credentials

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
  Serial.println("Connected to WiFi");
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

float readDistanceCM() {
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);

  long duration = pulseIn(ECHO_PIN, HIGH, 30000); // 30ms timeout ~ 5m max range
  if (duration == 0) {
    return -1; // no echo received, out of range or wiring issue
  }
  return duration * 0.034 / 2;
}

void setup() {
  Serial.begin(115200);
  dht.begin();
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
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
  client.loop();

  float temp = dht.readTemperature();
  float hum = dht.readHumidity();
  int light = analogRead(LDR_PIN);
  float distance = readDistanceCM();

  if (isnan(temp) || isnan(hum)) {
    Serial.println("Failed to read from DHT sensor, skipping this cycle");
    delay(5000);
    return;
  }

  JsonDocument doc; // works for ArduinoJson v7; use StaticJsonDocument<200> doc; if you have v6 installed
  doc["temperature"] = temp;
  doc["humidity"] = hum;
  doc["light"] = light;
  doc["distance"] = distance;

  char buffer[256];
  serializeJson(doc, buffer);

  client.publish("esp32/GROUP_27/data", buffer); // replace with your actual student ID

  Serial.print("Published: ");
  Serial.println(buffer);

  delay(5000); // publish every 5 seconds
}