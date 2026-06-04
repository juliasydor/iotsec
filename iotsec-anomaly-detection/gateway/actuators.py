"""
Sinalizacao fisica no gateway: LED RGB (catodo comum) + buzzer ativo.
Usa gpiozero (padrao no Raspberry Pi OS).

Em ambientes sem GPIO (ex.: testar a inferencia em um PC), os atuadores
caem automaticamente para um modo "mock" que apenas registra em log,
permitindo executar o pipeline sem o hardware.
"""
import logging
from time import sleep

import config

log = logging.getLogger("actuators")

try:
    from gpiozero import RGBLED, Buzzer

    # LED RGB catodo comum -> active_high=True (nivel alto acende).
    _led = RGBLED(red=config.LED_R_PIN,
                  green=config.LED_G_PIN,
                  blue=config.LED_B_PIN,
                  active_high=True)
    _buzzer = Buzzer(config.BUZZER_PIN)
    _GPIO_OK = True
    log.info("gpiozero inicializado (LED RGB + buzzer).")
except Exception as exc:  # ImportError ou ambiente sem GPIO
    _GPIO_OK = False
    log.warning("GPIO indisponivel (%s). Atuadores em modo mock.", exc)


def sinalizar_normal():
    """Estado benigno: LED verde, buzzer desligado."""
    if _GPIO_OK:
        _led.color = (0, 1, 0)
    else:
        log.info("[mock] LED verde (trafego benigno).")


def sinalizar_anomalia(duracao: float = 2.0):
    """Anomalia detectada: LED vermelho + buzzer por `duracao` segundos."""
    if _GPIO_OK:
        _led.color = (1, 0, 0)
        _buzzer.on()
        sleep(duracao)
        _buzzer.off()
    else:
        log.info("[mock] LED vermelho + buzzer por %.1fs (ANOMALIA).", duracao)
