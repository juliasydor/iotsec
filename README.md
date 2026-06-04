# Detecção de Anomalias em Redes IoT com Machine Learning

Sistema embarcado de **detecção de anomalias** para redes IoT, operando na
**borda** (*edge*). Uma rede prototipada com **ESP32** é monitorada por um
**Raspberry Pi 4** que atua como *gateway*: hospeda o broker MQTT, captura o
tráfego, executa um modelo **Random Forest** treinado sobre o dataset
**CICIoT2023** e dispara respostas automatizadas (sinalização e contenção física).

> Trabalho da disciplina de IoT — Universidade Presbiteriana Mackenzie (UPM).
> Autores: Julia Sydor, Leandro Carlos Fernandes, André Luis De Oliveira.

---

## 1. Descrição e reprodução

A solução organiza-se em três camadas:

1. **Dispositivos IoT** — três nós ESP32 com sensores (DHT22, PIR) e um atuador (relé).
2. **Gateway** — Raspberry Pi 4: broker Mosquitto + captura de tráfego + inferência.
3. **Resposta** — LED RGB e buzzer no gateway; relé como corte de energia (contenção).

Para reproduzir:

1. Monte o hardware conforme [`docs/hardware.md`](docs/hardware.md).
2. Treine o modelo: [`ml/README.md`](ml/README.md).
3. Configure o gateway e suba broker/captura/inferência: [`gateway/README.md`](gateway/README.md).
4. Grave os firmwares nos ESP32: [`firmware/README.md`](firmware/README.md).

## 2. Estrutura do repositório

```
iotsec-anomaly-detection/
├── firmware/                 # Sketches Arduino dos nós ESP32
│   ├── esp32_node1_dht22/    #   ESP32-1: sensor DHT22
│   ├── esp32_node2_pir/      #   ESP32-2: sensor PIR (interrupção)
│   └── esp32_node3_relay/    #   ESP32-3: atuador relé (assina QoS 1)
├── gateway/                  # Código do Raspberry Pi
│   ├── config.py             #   Configuração central
│   ├── features.py           #   Definição canônica das features
│   ├── capture.py            #   tcpdump + CICFlowMeter
│   ├── inference.py          #   Inferência + resposta automatizada
│   └── actuators.py          #   LED RGB + buzzer
├── ml/                       # Pipeline de treino offline
│   ├── train.py              #   Treino do Random Forest
│   ├── evaluate.py           #   Métricas + matriz de confusão
│   └── features.py           #   (idêntico a gateway/features.py)
├── mosquitto/                # Configuração do broker MQTT
├── tools/                    # Ferramenta de medição de latência
└── docs/                     # Documentação de hardware
```

## 3. Hardware

Lista completa, mapeamento de GPIO e ligações em
[`docs/hardware.md`](docs/hardware.md). Resumo: 3× ESP32 DevKit V1, 1× Raspberry
Pi 4, sensor DHT22, sensor PIR HC-SR501, módulo relé optoacoplado, LED RGB,
buzzer e os componentes passivos de suporte.

## 4. Software

| Camada | Linguagem / runtime | Principais bibliotecas |
|---|---|---|
| Firmware (ESP32) | C++ (Arduino) | PubSubClient, DHT (Adafruit) |
| Gateway (RPi) | Python 3.11 | paho-mqtt, scikit-learn, gpiozero |
| ML (treino) | Python 3.11 | scikit-learn, imbalanced-learn (SMOTE), pandas |

Ferramentas de apoio: Eclipse Mosquitto 2.0 (broker), tcpdump/Wireshark
(captura), CICFlowMeter (extração de fluxos), Fritzing (esquemático).

## 5. Comunicação (TCP/IP + MQTT)

Todos os dispositivos operam sobre Wi-Fi 2,4 GHz (TCP/IP). A camada de aplicação
usa **MQTT** (broker Mosquitto, portas 1883 e 8883/TLS), modelo
*publish/subscribe*. Estrutura de tópicos:

| Tópico | Sentido | QoS | Conteúdo |
|---|---|---|---|
| `iotsec/sensor/{id}/dados` | ESP32 → gateway | 0 | Leituras de sensores |
| `iotsec/atuador/{id}/comando` | gateway → ESP32-3 | 1 | Acionamento do relé |
| `iotsec/atuador/{id}/status` | ESP32-3 → gateway | 0 | Confirmação |
| `iotsec/anomalia/alerta` | gateway → assinantes | 1 | Alertas de anomalia |

## 6. Pipeline de detecção

`tcpdump` (PCAP rotativos, janelas de 5 s) → `CICFlowMeter` (features de fluxo)
→ `StandardScaler` → `RandomForest` → decisão. Fluxos anômalos com confiança
**> 0,85** disparam alerta MQTT + LED vermelho + buzzer; ataques **críticos**
(DDoS/exfiltração) acionam o corte do relé.

## 7. Medição de tempos de resposta

Use [`tools/measure_latency.py`](tools/measure_latency.py) para obter as quatro
medições por sensor/atuador exigidas no relatório (comando→ação e
detecção→chegada no MQTT).

## Licença

[MIT](LICENSE).
