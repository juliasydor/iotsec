# Hardware — Detecção de Anomalias em Redes IoT

Documentação das plataformas, sensores, atuadores e interfaces de comunicação.

## Plataformas de desenvolvimento

| Qtd. | Componente | Função |
|---|---|---|
| 3 | ESP32 DevKit V1 | Nós IoT (sensores e atuador) |
| 1 | Raspberry Pi 4 Model B (4 GB) | Gateway: broker MQTT, captura de tráfego e inferência |
| 1 | microSD 32 GB Classe 10 | Raspberry Pi OS Lite 64-bit |
| 1 | Roteador Wi-Fi 2,4 GHz isolado | Rede dedicada ao experimento |

## Sensores

| Componente | Nó | Interface | Observações |
|---|---|---|---|
| DHT22 (AM2302) — temperatura/umidade | ESP32-1 | GPIO 4 | Pull-up de 10 kΩ entre VCC e DATA |
| PIR HC-SR501 — presença | ESP32-2 | GPIO 13 | Saída digital; lida por interrupção (RISING) |

## Atuadores

| Componente | Nó/Host | Interface | Observações |
|---|---|---|---|
| Módulo relé 1 canal 5 V optoacoplado | ESP32-3 | GPIO 14 | Acionamento **ativo-baixo**; estado normal = ligado |
| LED RGB cátodo comum | Raspberry Pi | GPIO 17 (R), 27 (G), 22 (B) | Resistores de 220 Ω por canal |
| Buzzer ativo 5 V | Raspberry Pi | GPIO 18 | Sinalização sonora de anomalia |

## Mapeamento de GPIO — resumo

```
ESP32-1   DHT22 DATA ........ GPIO 4   (+ pull-up 10k)
ESP32-2   PIR OUT ........... GPIO 13  (interrupção RISING)
ESP32-3   RELÉ IN ........... GPIO 14  (ativo-baixo)

Raspberry Pi 4
          LED R ............. GPIO 17  (+ 220 Ω)
          LED G ............. GPIO 27  (+ 220 Ω)
          LED B ............. GPIO 22  (+ 220 Ω)
          BUZZER ............ GPIO 18
```

## Materiais auxiliares

- Resistores: 220 Ω (limitação de corrente do LED) e 10 kΩ (pull-up do DHT22)
- Protoboards de 830 pontos
- Cabos jumper macho-macho e macho-fêmea
- Fonte regulada 5 V / 2 A para alimentação dos ESP32

## Interfaces, protocolos e módulos de comunicação

- **Wi-Fi 2,4 GHz (TCP/IP):** todos os nós e o gateway compartilham o mesmo
  segmento de rede, permitindo a captura passiva de tráfego pelo gateway.
- **MQTT (camada de aplicação):** broker Eclipse Mosquitto no Raspberry Pi,
  portas 1883 (texto puro, rede local) e 8883 (TLS, integrações futuras).
  Biblioteca PubSubClient nos ESP32; paho-mqtt no gateway.

### Estrutura de tópicos MQTT

| Tópico | Sentido | QoS | Conteúdo |
|---|---|---|---|
| `iotsec/sensor/{id}/dados` | ESP32 → gateway | 0 | Leituras de sensores (JSON) |
| `iotsec/atuador/{id}/comando` | gateway → ESP32-3 | 1 | Comando de acionamento do relé |
| `iotsec/atuador/{id}/status` | ESP32-3 → gateway | 0 | Confirmação de acionamento |
| `iotsec/anomalia/alerta` | gateway → assinantes | 1 | Alertas (timestamp, IP, classe, confiança) |

> **Nota sobre QoS:** a biblioteca PubSubClient publica em QoS 0; a garantia
> "ao menos uma vez" (QoS 1) é aplicada nas **assinaturas** (comandos críticos
> do relé). Para publish estritamente em QoS 1, utilizar a biblioteca
> `256dpi/arduino-mqtt`.
