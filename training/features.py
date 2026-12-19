"""Cálculo de MFCC.

Los parámetros (frecuencia de muestreo, ventana, salto, nº de coeficientes) deben ser
idénticos en el PC (entrenamiento) y en la placa (board/mfcc_board.py).
"""

SAMPLE_RATE = 16000
DURATION_S = 1.0
N_MFCC = 13
N_FFT = 512
HOP_LENGTH = 256


def compute_mfcc(signal):
    """Devuelve la matriz MFCC (n_mfcc x frames) de una señal de ~1 s."""
    raise NotImplementedError  # TODO
