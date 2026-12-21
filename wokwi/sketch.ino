/*
 * Space Technology - Satellite Telemetry & Health Monitoring Simulator (Wokwi ESP32)
 * Virtual Sensors: Battery Voltage (GPIO34), Solar Power (GPIO35), Internal Temp (DHT22 GPIO15)
 * Status Beacon: Fault LED (GPIO2), Comm Link LED (GPIO4)
 * Transport: MQTT Telemetry Packets -> space/sat-tn-01/telemetry
 */

#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>

#define TEMP_PIN 15
#define BATT_PIN 34
#define SOLAR_PIN 35
#define FAULT_LED 2
#define COMM_LED 4

const char* WIFI_SSID = "Wokwi-GUEST";
const char* WIFI_PASS = "";
const char* MQTT_BROKER = "broker.hivemq.com";
const char* MQTT_TOPIC = "space/sat-tn-01/telemetry";

WiFiClient espClient;
PubSubClient mqtt(espClient);
DHT dht(TEMP_PIN, DHT22);

uint32_t seqId = 1;
unsigned long lastTx = 0;

void setup() {
  Serial.begin(115200);
  pinMode(FAULT_LED, OUTPUT);
  pinMode(COMM_LED, OUTPUT);
  dht.begin();
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) delay(300);
  mqtt.setServer(MQTT_BROKER, 1883);
}

void loop() {
  if (!mqtt.connected()) {
    mqtt.connect(("sat-esp32-" + String(random(1000, 9999))).c_str());
  }
  mqtt.loop();

  if (millis() - lastTx >= 2000) {
    lastTx = millis();
    float battV = 6.0 + (analogRead(BATT_PIN) / 4095.0) * 2.4;
    float solarW = (analogRead(SOLAR_PIN) / 4095.0) * 24.0;
    float busTemp = dht.readTemperature();
    if (isnan(busTemp)) busTemp = 22.5;

    bool fault = (battV < 6.6 || busTemp > 55.0 || busTemp < -15.0);
    digitalWrite(FAULT_LED, fault ? HIGH : LOW);
    digitalWrite(COMM_LED, HIGH);

    const char* orbit = (solarW > 4.0) ? "SUNLIT" : "ECLIPSE";
    char pkt[256];
    snprintf(
      pkt,
      sizeof(pkt),
      "{\"sat_id\":\"SAT-TN-01\",\"seq\":%lu,\"orbit\":\"%s\",\"battery_v\":%.2f,\"solar_w\":%.2f,\"temp_c\":%.1f,\"rssi_dbm\":-78,\"fault\":%s}",
      (unsigned long)seqId++, orbit, battV, solarW, busTemp, fault ? "true" : "false"
    );
    mqtt.publish(MQTT_TOPIC, pkt);
    Serial.println(pkt);
  }
}
