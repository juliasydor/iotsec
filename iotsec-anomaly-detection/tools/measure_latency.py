#!/usr/bin/env python3
"""
Medicao dos tempos de resposta do sistema (artigo, secao 4.4 / instrucao 7).

A tarefa pede quatro medicoes por sensor e por atuador. Esta ferramenta apoia
essas medicoes a partir de qualquer maquina conectada ao broker.

Modos:

  Sensores (DHT22 / PIR) - latencia deteccao -> chegada no MQTT:
      python measure_latency.py --modo sensor --topico iotsec/sensor/esp32-02/dados
    A cada mensagem recebida, imprime o horario de chegada com precisao de ms.
    Provoque o evento fisico (mover-se diante do PIR; ou aguardar a publicacao
    periodica do DHT22) e registre o intervalo entre o estimulo e a chegada.
    Para o DHT22, alternativamente, use o campo "ts" do payload para correlacao.

  Atuador (rele) - latencia comando -> acao:
      python measure_latency.py --modo rele
    Publica um comando (alternando ON/OFF) embutindo um timestamp, assina o
    topico de status do rele e calcula o intervalo entre o envio do comando e
    a confirmacao publicada pelo ESP32-3.

Repita cada medicao 4x e use as medias na tabela do artigo.
"""
import argparse
import json
import time

import paho.mqtt.client as mqtt

BROKER = "localhost"
PORT = 1883
TOPIC_STATUS_RELE = "iotsec/atuador/esp32-03/status"
TOPIC_COMANDO_RELE = "iotsec/atuador/esp32-03/comando"


def modo_sensor(topico: str):
    def on_connect(c, u, flags, rc, props=None):
        c.subscribe(topico, qos=1)
        print(f"Inscrito em {topico}. Aguardando eventos (Ctrl+C para sair)...")

    def on_message(c, u, msg):
        chegada = time.time()
        print(f"[{chegada:.3f}] {msg.topic} -> {msg.payload.decode(errors='ignore')}")

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(BROKER, PORT, 60)
    client.loop_forever()


def modo_rele():
    estado = {"t_envio": None, "ligado": False}

    def on_connect(c, u, flags, rc, props=None):
        c.subscribe(TOPIC_STATUS_RELE, qos=1)
        enviar_comando(c)

    def enviar_comando(c):
        estado["ligado"] = not estado["ligado"]
        comando = "ON" if estado["ligado"] else "OFF"
        estado["t_envio"] = time.time()
        c.publish(TOPIC_COMANDO_RELE, comando, qos=1)
        print(f"Comando '{comando}' enviado em t={estado['t_envio']:.3f}")

    def on_message(c, u, msg):
        chegada = time.time()
        if estado["t_envio"] is not None:
            latencia_ms = (chegada - estado["t_envio"]) * 1000.0
            print(f"  status: {msg.payload.decode(errors='ignore')}")
            print(f"  latencia comando->acao: {latencia_ms:.1f} ms\n")
        time.sleep(3)
        enviar_comando(c)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(BROKER, PORT, 60)
    client.loop_forever()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modo", choices=["sensor", "rele"], required=True)
    ap.add_argument("--topico", help="topico do sensor (modo sensor)")
    args = ap.parse_args()

    if args.modo == "sensor":
        if not args.topico:
            ap.error("--topico e obrigatorio no modo sensor")
        modo_sensor(args.topico)
    else:
        modo_rele()


if __name__ == "__main__":
    main()
