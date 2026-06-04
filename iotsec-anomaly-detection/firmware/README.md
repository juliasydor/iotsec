# Firmware — Nós ESP32

Três sketches Arduino, um por nó. Programados com a **Arduino IDE 2.3** + extensão
**ESP32 Core** (placa: *ESP32 Dev Module*).

## Bibliotecas necessárias

Instalar pelo Gerenciador de Bibliotecas da Arduino IDE:

- **PubSubClient** (Nick O'Leary) — cliente MQTT
- **DHT sensor library** (Adafruit) — apenas o nó 1
- **Adafruit Unified Sensor** — dependência da anterior

## Antes de gravar

Em cada `.ino`, ajuste:

```cpp
const char* WIFI_SSID     = "IOTSEC_LAB";       // SSID da rede do experimento
const char* WIFI_PASSWORD = "troque_esta_senha"; // senha
const char* MQTT_HOST     = "192.168.50.1";      // IP do Raspberry Pi (gateway)
```

## Nós

| Sketch | Nó | Função | GPIO |
|---|---|---|---|
| `esp32_node1_dht22/` | ESP32-1 | Publica temperatura/umidade a cada 30 s | DHT22 → 4 |
| `esp32_node2_pir/` | ESP32-2 | Publica evento ao detectar movimento (interrupção) | PIR → 13 |
| `esp32_node3_relay/` | ESP32-3 | Assina comando (QoS 1) e aciona o relé | Relé → 14 |

Detalhes de ligação em [`../docs/hardware.md`](../docs/hardware.md).

## Nota sobre QoS

PubSubClient **publica em QoS 0**. A garantia "ao menos uma vez" (QoS 1) vale
para a **assinatura** do nó do relé (`mqtt.subscribe(topico, 1)`), cobrindo os
comandos críticos. Para *publish* em QoS 1, troque para `256dpi/arduino-mqtt`.
