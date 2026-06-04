# Gateway — Raspberry Pi 4

Hospeda o broker MQTT, captura o tráfego da rede, executa o modelo de
inferência e aciona a sinalização física.

## Pré-requisitos (Raspberry Pi OS Lite 64-bit)

```bash
sudo apt update
sudo apt install -y mosquitto mosquitto-clients tcpdump python3-pip python3-venv
# CICFlowMeter (Java) deve ser instalado separadamente — ver docs do projeto.
```

## Broker MQTT

```bash
sudo cp ../mosquitto/mosquitto.conf /etc/mosquitto/conf.d/iotsec.conf
sudo systemctl restart mosquitto
# teste:
mosquitto_sub -t 'iotsec/#' -v
```

## Ambiente Python

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Artefatos do modelo

Copie do PC de treino (ver `../ml/`) via SCP:

```bash
scp pc:/caminho/ml/artifacts/*.joblib ../ml/artifacts/
```

Ou ajuste `MODEL_DIR` em `config.py`.

## Execução

Em dois terminais (ou via `systemd`):

```bash
# 1) captura de tráfego + extração de fluxos (requer privilégios)
sudo -E python3 capture.py

# 2) inferência em tempo real + resposta automatizada
python3 inference.py
```

## Arquivos

| Arquivo | Função |
|---|---|
| `config.py` | Configuração central (broker, tópicos, GPIO, limiares, caminhos) |
| `features.py` | Definição canônica das features (idêntico a `ml/features.py`) |
| `capture.py` | tcpdump (PCAP rotativos) → CICFlowMeter (CSV de fluxos) |
| `inference.py` | Classificação dos fluxos e disparo das ações (alerta, LED/buzzer, relé) |
| `actuators.py` | Controle do LED RGB + buzzer (gpiozero; *mock* sem GPIO) |

## Critério de resposta

- Benigno → LED **verde**.
- Anomalia com confiança **> 0,85** → alerta MQTT + LED **vermelho** + buzzer (2 s).
- Anomalia **crítica** (DDoS/exfiltração) → comando `OFF` ao relé (contenção física).
