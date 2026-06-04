#!/usr/bin/env python3
"""
Etapas de inferencia e resposta automatizada (artigo, secoes 3.5 e 3.6).

Para cada CSV de fluxos produzido pelo CICFlowMeter (em FLOW_CSV_DIR):
  1. carrega o modelo Random Forest, o scaler e o label encoder;
  2. classifica cada fluxo (benigno x tipo de ataque) e obtem a confianca;
  3. fluxos benignos -> LED verde;
  4. fluxos anomalos com confianca > 0.85:
       a) publica alerta em iotsec/anomalia/alerta (timestamp, IP origem,
          classe, confianca);
       b) aciona LED vermelho + buzzer por 2 s;
       c) se a classe for critica (DDoS/exfiltracao), envia comando OFF ao
          rele (esp32-03) para contencao fisica.
"""
import json
import logging
import os
import time
from datetime import datetime, timezone

import joblib
import paho.mqtt.client as mqtt

import config
import actuators
from features import load_flow_dataframe, FEATURE_COLUMNS

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s [inference] %(message)s")
log = logging.getLogger("inference")


def carregar_artefatos():
    log.info("Carregando modelo, scaler e label encoder...")
    model = joblib.load(config.MODEL_PATH)
    scaler = joblib.load(config.SCALER_PATH)
    label_encoder = joblib.load(config.ENCODER_PATH)
    return model, scaler, label_encoder


def is_critico(classe: str) -> bool:
    classe_l = classe.lower()
    return any(classe_l.startswith(p.lower()) for p in config.CRITICAL_PREFIXES)


def conectar_mqtt() -> mqtt.Client:
    # paho-mqtt 2.x exige a versao da API de callbacks.
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                         client_id=config.MQTT_CLIENT_ID)
    client.connect(config.MQTT_HOST, config.MQTT_PORT, config.MQTT_KEEPALIVE)
    client.loop_start()
    log.info("Conectado ao broker MQTT em %s:%s", config.MQTT_HOST, config.MQTT_PORT)
    return client


def publicar_alerta(client: mqtt.Client, info: dict):
    client.publish(config.TOPIC_ALERTA, json.dumps(info), qos=1)
    log.warning("ALERTA -> %s", info)


def cortar_rele(client: mqtt.Client):
    topico = config.TOPIC_ATUADOR_FMT.format(device=config.RELAY_DEVICE_ID)
    client.publish(topico, "OFF", qos=1)
    log.warning("Comando OFF enviado ao rele (%s) - contencao fisica.", topico)


def processar_csv(path, model, scaler, label_encoder, client):
    try:
        df = load_flow_dataframe(path)
    except Exception as exc:
        log.error("Falha ao ler %s: %s", path, exc)
        return
    if df.empty:
        return

    X = df[FEATURE_COLUMNS].to_numpy()
    X = scaler.transform(X)

    probas = model.predict_proba(X)
    pred_idx = probas.argmax(axis=1)
    pred_encoded = model.classes_[pred_idx]
    confs = probas.max(axis=1)
    classes = label_encoder.inverse_transform(pred_encoded)

    houve_anomalia = False
    for i, classe in enumerate(classes):
        conf = float(confs[i])

        if classe == config.BENIGN_CLASS:
            continue
        if conf < config.CONFIDENCE_THRESHOLD:
            continue

        houve_anomalia = True
        info = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "src_ip": str(df.iloc[i].get("src_ip", "desconhecido")),
            "classe": str(classe),
            "confianca": round(conf, 4),
        }
        publicar_alerta(client, info)
        actuators.sinalizar_anomalia(duracao=2.0)
        if is_critico(classe):
            cortar_rele(client)

    if not houve_anomalia:
        actuators.sinalizar_normal()


def main():
    os.makedirs(config.FLOW_CSV_DIR, exist_ok=True)
    model, scaler, label_encoder = carregar_artefatos()
    client = conectar_mqtt()
    actuators.sinalizar_normal()

    processados = set()
    log.info("Vigiando %s por novos fluxos...", config.FLOW_CSV_DIR)
    try:
        while True:
            for nome in sorted(os.listdir(config.FLOW_CSV_DIR)):
                if not nome.endswith(".csv"):
                    continue
                caminho = os.path.join(config.FLOW_CSV_DIR, nome)
                if caminho in processados:
                    continue
                processar_csv(caminho, model, scaler, label_encoder, client)
                processados.add(caminho)
            time.sleep(1)
    except KeyboardInterrupt:
        log.info("Encerrando inferencia...")
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
