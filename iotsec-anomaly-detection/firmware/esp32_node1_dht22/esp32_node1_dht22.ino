/*
 * ============================================================================
 *  No IoT 1 - Sensor de temperatura e umidade DHT22
 *  Projeto: Deteccao de Anomalias em Redes IoT com Machine Learning
 *  Plataforma: ESP32 DevKit V1
 * ============================================================================
 *
 *  Funcao:
 *    Realiza leituras do DHT22 a cada 30 s e publica temperatura e umidade
 *    no broker MQTT, topico: iotsec/sensor/esp32-01/dados
 *
 *  Ligacao (ver docs/hardware.md):
 *    DHT22 DATA -> GPIO 4 (com resistor de pull-up de 10k entre VCC e DATA)
 *    DHT22 VCC  -> 3V3      DHT22 GND -> GND
 *
 *  Bibliotecas (Arduino IDE -> Gerenciador de Bibliotecas):
 *    - PubSubClient (Nick O'Leary)
 *    - DHT sensor library (Adafruit) + Adafruit Unified Sensor
 *
 *  Observacao sobre QoS:
 *    PubSubClient publica sempre em QoS 0. A garantia "ao menos uma vez"
 *    (QoS 1) aplica-se ao lado da assinatura (ver no3 do rele). Para publish
 *    estritamente em QoS 1, usar a biblioteca 256dpi/arduino-mqtt.
 * ============================================================================
 */

#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>

// ----------------------------- Rede Wi-Fi -----------------------------------
const char* WIFI_SSID     = "IOTSEC_LAB";
const char* WIFI_PASSWORD = "troque_esta_senha";

// ----------------------------- Broker MQTT ----------------------------------
const char* MQTT_HOST   = "192.168.50.1";   // IP do Raspberry Pi (gateway)
const int   MQTT_PORT   = 1883;
const char* DEVICE_ID   = "esp32-01";
const char* TOPIC_DADOS = "iotsec/sensor/esp32-01/dados";

// ----------------------------- Sensor DHT22 ---------------------------------
#define DHT_PIN  4
#define DHT_TYPE DHT22
DHT dht(DHT_PIN, DHT_TYPE);

const unsigned long INTERVALO_LEITURA_MS = 30000UL;  // 30 segundos
unsigned long ultimaLeitura = 0;

WiFiClient   espClient;
PubSubClient mqtt(espClient);

// --------------------------------------------------------------------------
void conectarWiFi() {
  Serial.printf("Conectando a %s", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.printf("\nWi-Fi conectado. IP: %s\n", WiFi.localIP().toString().c_str());
}

void conectarMQTT() {
  while (!mqtt.connected()) {
    Serial.print("Conectando ao broker MQTT... ");
    if (mqtt.connect(DEVICE_ID)) {
      Serial.println("conectado.");
    } else {
      Serial.printf("falha (rc=%d). Nova tentativa em 2 s.\n", mqtt.state());
      delay(2000);
    }
  }
}

// --------------------------------------------------------------------------
void setup() {
  Serial.begin(115200);
  dht.begin();
  conectarWiFi();
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
}

void loop() {
  if (!mqtt.connected()) conectarMQTT();
  mqtt.loop();

  unsigned long agora = millis();
  if (agora - ultimaLeitura >= INTERVALO_LEITURA_MS) {
    ultimaLeitura = agora;

    float temperatura = dht.readTemperature();   // graus Celsius
    float umidade     = dht.readHumidity();       // % UR

    if (isnan(temperatura) || isnan(umidade)) {
      Serial.println("Falha na leitura do DHT22.");
      return;
    }

    char payload[128];
    snprintf(payload, sizeof(payload),
             "{\"device\":\"%s\",\"temperatura\":%.1f,\"umidade\":%.1f,\"ts\":%lu}",
             DEVICE_ID, temperatura, umidade, agora);

    mqtt.publish(TOPIC_DADOS, payload);
    Serial.printf("Publicado em %s -> %s\n", TOPIC_DADOS, payload);
  }
}
