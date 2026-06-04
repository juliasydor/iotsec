/*
 * ============================================================================
 *  No IoT 3 - Atuador: modulo rele 1 canal 5V optoacoplado
 *  Projeto: Deteccao de Anomalias em Redes IoT com Machine Learning
 *  Plataforma: ESP32 DevKit V1
 * ============================================================================
 *
 *  Funcao:
 *    Assina o topico de comando e aciona o rele. O rele atua como dispositivo
 *    de corte de energia: em estado normal permanece LIGADO (energia fluindo);
 *    ao receber comando OFF (anomalia critica) DESLIGA, em estrategia de
 *    contencao fisica do dispositivo comprometido.
 *
 *    Topico de comando : iotsec/atuador/esp32-03/comando   (assinado, QoS 1)
 *    Topico de status  : iotsec/atuador/esp32-03/status    (confirmacao)
 *
 *  Ligacao (ver docs/hardware.md):
 *    Rele IN -> GPIO 14   (sinal de controle ATIVO-BAIXO)
 *    Rele VCC -> 5V       Rele GND -> GND
 *
 *  Bibliotecas:
 *    - PubSubClient (Nick O'Leary). A assinatura usa QoS 1, suportado pela
 *      biblioteca, garantindo entrega ao menos uma vez dos comandos criticos.
 * ============================================================================
 */

#include <WiFi.h>
#include <PubSubClient.h>

// ----------------------------- Rede Wi-Fi -----------------------------------
const char* WIFI_SSID     = "IOTSEC_LAB";
const char* WIFI_PASSWORD = "troque_esta_senha";

// ----------------------------- Broker MQTT ----------------------------------
const char* MQTT_HOST     = "192.168.50.1";
const int   MQTT_PORT     = 1883;
const char* DEVICE_ID     = "esp32-03";
const char* TOPIC_COMANDO = "iotsec/atuador/esp32-03/comando";
const char* TOPIC_STATUS  = "iotsec/atuador/esp32-03/status";

// ----------------------------- Atuador rele ---------------------------------
#define RELAY_PIN       14
// Modulo optoacoplado de acionamento ATIVO-BAIXO:
#define RELE_LIGADO     LOW
#define RELE_DESLIGADO  HIGH

WiFiClient   espClient;
PubSubClient mqtt(espClient);

// --------------------------------------------------------------------------
void publicarStatus(const char* estado) {
  char payload[96];
  snprintf(payload, sizeof(payload),
           "{\"device\":\"%s\",\"status\":\"%s\",\"ts\":%lu}",
           DEVICE_ID, estado, millis());
  mqtt.publish(TOPIC_STATUS, payload);
  Serial.printf("Status publicado -> %s\n", payload);
}

// Callback de mensagens recebidas no topico de comando.
// Aceita texto puro ("ON"/"OFF") ou JSON contendo "ON"/"OFF".
void callback(char* topic, byte* payload, unsigned int length) {
  String msg;
  for (unsigned int i = 0; i < length; i++) msg += (char)payload[i];
  msg.toUpperCase();
  Serial.printf("Comando recebido em %s: %s\n", topic, msg.c_str());

  if (msg.indexOf("OFF") >= 0 || msg.indexOf("DESLIGAR") >= 0) {
    digitalWrite(RELAY_PIN, RELE_DESLIGADO);   // corte de energia (contencao)
    publicarStatus("OFF");
  } else if (msg.indexOf("ON") >= 0 || msg.indexOf("LIGAR") >= 0) {
    digitalWrite(RELAY_PIN, RELE_LIGADO);      // restabelece energia
    publicarStatus("ON");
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
      mqtt.subscribe(TOPIC_COMANDO, 1);   // QoS 1
      Serial.printf("Inscrito em %s (QoS 1).\n", TOPIC_COMANDO);
    } else {
      Serial.printf("falha (rc=%d). Nova tentativa em 2 s.\n", mqtt.state());
      delay(2000);
    }
  }
}

// --------------------------------------------------------------------------
void setup() {
  Serial.begin(115200);
  pinMode(RELAY_PIN, OUTPUT);
  digitalWrite(RELAY_PIN, RELE_LIGADO);   // estado normal: energia disponivel
  conectarWiFi();
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setCallback(callback);
}

void loop() {
  if (!mqtt.connected()) conectarMQTT();
  mqtt.loop();
}
