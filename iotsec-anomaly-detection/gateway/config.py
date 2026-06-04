"""
Configuracao central do gateway (Raspberry Pi 4).
Valores podem ser sobrescritos por variaveis de ambiente.
"""
import os

# --------------------------------------------------------------------------
# Broker MQTT (Eclipse Mosquitto hospedado no proprio gateway)
# --------------------------------------------------------------------------
MQTT_HOST      = os.getenv("MQTT_HOST", "localhost")
MQTT_PORT      = int(os.getenv("MQTT_PORT", "1883"))
MQTT_KEEPALIVE = 60
MQTT_CLIENT_ID = "gateway-inference"

# --------------------------------------------------------------------------
# Topicos (hierarquia de tres niveis - ver artigo, secao 3.4)
# --------------------------------------------------------------------------
TOPIC_SENSOR_WILDCARD = "iotsec/sensor/#"
TOPIC_ATUADOR_FMT     = "iotsec/atuador/{device}/comando"
TOPIC_ALERTA          = "iotsec/anomalia/alerta"

RELAY_DEVICE_ID = "esp32-03"   # no que controla o rele (contencao fisica)

# --------------------------------------------------------------------------
# Inferencia
# --------------------------------------------------------------------------
CONFIDENCE_THRESHOLD = 0.85          # confianca minima para disparar acao
BENIGN_CLASS         = "BenignTraffic"  # ajuste ao rotulo benigno do dataset
# Classes que disparam o corte do rele (ataques criticos). A comparacao usa
# prefixo, caso-insensitivo. Ajuste conforme a taxonomia do seu dataset.
CRITICAL_PREFIXES    = ("DDoS", "Exfil")

# --------------------------------------------------------------------------
# Caminhos de artefatos e dados
# --------------------------------------------------------------------------
BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR   = os.getenv("MODEL_DIR", os.path.join(BASE_DIR, "..", "ml", "artifacts"))
MODEL_PATH  = os.path.join(MODEL_DIR, "model.joblib")
SCALER_PATH = os.path.join(MODEL_DIR, "scaler.joblib")
ENCODER_PATH = os.path.join(MODEL_DIR, "label_encoder.joblib")

CAPTURE_DIR  = os.getenv("CAPTURE_DIR",  "/tmp/iotsec/pcap")   # PCAP rotativos
FLOW_CSV_DIR = os.getenv("FLOW_CSV_DIR", "/tmp/iotsec/flows")  # CSVs do CICFlowMeter

# --------------------------------------------------------------------------
# Captura de trafego
# --------------------------------------------------------------------------
CAPTURE_IFACE      = os.getenv("CAPTURE_IFACE", "wlan0")
CAPTURE_ROTATE_SEC = 5     # janela de captura (artigo: janelas de 5 s)
# Comando do CICFlowMeter (Java). Recebe <pasta_pcap> <pasta_saida_csv>.
CICFLOWMETER_CMD = os.getenv(
    "CICFLOWMETER_CMD",
    "cicflowmeter -f {pcap} -c {csv}"   # ajuste ao binario instalado
)

# --------------------------------------------------------------------------
# GPIO do Raspberry Pi (sinalizacao no gateway - ver artigo, secao 3.3)
# --------------------------------------------------------------------------
LED_R_PIN  = 17
LED_G_PIN  = 27
LED_B_PIN  = 22
BUZZER_PIN = 18
