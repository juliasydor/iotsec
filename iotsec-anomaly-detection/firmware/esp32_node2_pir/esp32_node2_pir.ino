/*
 * ============================================================================
 *  No IoT 2 - Sensor de presenca PIR HC-SR501
 *  Projeto: Deteccao de Anomalias em Redes IoT com Machine Learning
 *  Plataforma: ESP32 DevKit V1
 * ============================================================================
 *
 *  Funcao:
 *    Monitora o sensor PIR por interrupcao de borda de subida (RISING) no
 *    GPIO 13 e publica um evento de deteccao de movimento no broker MQTT,
 *    topico: iotsec/sensor/esp32-02/dados
 *
 *  Ligacao (ver docs/hardware.md):
 *    PIR OUT -> GPIO 13      PIR VCC -> 5V      PIR GND -> GND
 *
 *  Bibliotecas:
 *    - PubSubClient (Nick O'Leary)
 * ============================================================================
 */

#include <WiFi.h>
#include <PubSubClient.h>

// ----------------------------- Rede Wi-Fi -----------------------------------
const char* WIFI_SSID     = "IOTSEC_LAB";
const char* WIFI_PASSWORD = "troque_esta_senha";

// ----------------------------- Broker MQTT ----------------------------------
const char* MQTT_HOST   = "192.168.50.1";
const int   MQTT_PORT   = 1883;
const char* DEVICE_ID   = "esp32-02";
const char* TOPIC_DADOS = "iotsec/sensor/esp32-02/dados";

// ----------------------------- Sensor PIR -----------------------------------
#define PIR_PIN 13

volatile bool          movimentoDetectado = false;
volatile unsigned long ultimoEventoMs     = 0;
const unsigned long    DEBOUNCE_MS        = 2000;  // ignora reativacoes < 2 s

WiFiClient   espClient;
PubSubClient mqtt(espClient);

// Rotina de interrupcao: marca o evento e aplica debounce em software.
void IRAM_ATTR onMovimento() {
  unsigned long agora = millis();
  if (agora - ultimoEventoMs > DEBOUNCE_MS) {
    movimentoDetectado = true;
    ultimoEventoMs     = agora;
  }
}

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
  pinMode(PIR_PIN, INPUT);
  attachInterrupt(digitalPinToInterrupt(PIR_PIN), onMovimento, RISING);
  conectarWiFi();
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
}

void loop() {
  if (!mqtt.connected()) conectarMQTT();
  mqtt.loop();

  if (movimentoDetectado) {
    movimentoDetectado = false;

    char payload[128];
    snprintf(payload, sizeof(payload),
             "{\"device\":\"%s\",\"evento\":\"movimento\",\"ts\":%lu}",
             DEVICE_ID, millis());

    mqtt.publish(TOPIC_DADOS, payload);
    Serial.printf("Publicado em %s -> %s\n", TOPIC_DADOS, payload);
  }
}
