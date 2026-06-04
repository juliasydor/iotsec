#!/usr/bin/env python3
"""
Etapa de captura e extracao de caracteristicas (artigo, secao 3.5).

Fluxo:
  1. tcpdump em modo promiscuo na interface Wi-Fi, gravando PCAP rotativos
     (uma nova captura a cada CAPTURE_ROTATE_SEC segundos);
  2. para cada PCAP finalizado, executa o CICFlowMeter, gerando um CSV de
     fluxos em FLOW_CSV_DIR (consumido por inference.py);
  3. remove o PCAP ja processado.

Requisitos no Raspberry Pi:
  - tcpdump            (sudo apt install tcpdump)
  - CICFlowMeter (Java) instalado e acessivel via config.CICFLOWMETER_CMD
  - executar com privilegios para captura (sudo ou setcap em tcpdump)
"""
import logging
import os
import signal
import subprocess
import sys
import time

import config

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s [capture] %(message)s")
log = logging.getLogger("capture")

_tcpdump_proc = None


def _preparar_dirs():
    os.makedirs(config.CAPTURE_DIR, exist_ok=True)
    os.makedirs(config.FLOW_CSV_DIR, exist_ok=True)


def iniciar_tcpdump():
    """Inicia o tcpdump gravando PCAP rotativos."""
    global _tcpdump_proc
    padrao = os.path.join(config.CAPTURE_DIR, "cap_%Y%m%d_%H%M%S.pcap")
    cmd = [
        "tcpdump",
        "-i", config.CAPTURE_IFACE,
        "-n",
        "-G", str(config.CAPTURE_ROTATE_SEC),  # rotaciona a cada N segundos
        "-w", padrao,
        "-Z", "root",
    ]
    log.info("Iniciando captura: %s", " ".join(cmd))
    _tcpdump_proc = subprocess.Popen(cmd)


def processar_pcap(pcap_path: str):
    """Converte um PCAP em CSV de fluxos usando o CICFlowMeter."""
    cmd = config.CICFLOWMETER_CMD.format(pcap=pcap_path, csv=config.FLOW_CSV_DIR)
    log.info("Processando %s", os.path.basename(pcap_path))
    try:
        subprocess.run(cmd, shell=True, check=True)
    except subprocess.CalledProcessError as exc:
        log.error("CICFlowMeter falhou para %s: %s", pcap_path, exc)
        return
    try:
        os.remove(pcap_path)
    except OSError:
        pass


def _arquivo_estavel(path: str, intervalo: float = 1.0) -> bool:
    """Verifica se o arquivo parou de crescer (captura finalizada)."""
    try:
        t0 = os.path.getsize(path)
        time.sleep(intervalo)
        return t0 == os.path.getsize(path)
    except OSError:
        return False


def _encerrar(signum, frame):
    log.info("Encerrando captura...")
    if _tcpdump_proc:
        _tcpdump_proc.terminate()
    sys.exit(0)


def main():
    _preparar_dirs()
    signal.signal(signal.SIGINT, _encerrar)
    signal.signal(signal.SIGTERM, _encerrar)

    iniciar_tcpdump()
    processados = set()

    log.info("Vigiando %s por novos PCAP...", config.CAPTURE_DIR)
    while True:
        for nome in sorted(os.listdir(config.CAPTURE_DIR)):
            if not nome.endswith(".pcap"):
                continue
            caminho = os.path.join(config.CAPTURE_DIR, nome)
            if caminho in processados:
                continue
            if _arquivo_estavel(caminho):
                processar_pcap(caminho)
                processados.add(caminho)
        time.sleep(1)


if __name__ == "__main__":
    main()
