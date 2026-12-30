"""Prueba del camino ARM -> DMA -> FIFO -> DMA -> ARM en la PYNQ-Z2.

Necesita fifo.bit y fifo.hwh (pasos en vivado/README.md) en esta misma carpeta.
Desde un terminal de Jupyter:  sudo -E python3 prueba_dma.py
"""

import os
import sys
import time

import numpy as np
from pynq import Overlay, allocate

BITSTREAM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fifo.bit")
TAMANOS = [1, 16, 1000, 2048, 100_000, 1_000_000]  # palabras de 32 bits
ESPERA_S = 5.0


def esperar(canal, nombre):
    """Como canal.wait(), pero con límite de tiempo para no quedarse colgado."""
    limite = time.perf_counter() + ESPERA_S
    while not canal.idle:
        if canal.error:
            raise RuntimeError(f"el canal {nombre} del DMA ha dado un error")
        if time.perf_counter() > limite:
            raise TimeoutError(f"el canal {nombre} del DMA no termina")
    canal.wait()  # ya ha terminado, pero es quien invalida la caché del buffer de salida


def ida_y_vuelta(dma, n, rng):
    """Envía n palabras aleatorias y devuelve (coinciden, segundos)."""
    entrada = allocate(shape=(n,), dtype=np.uint32)
    salida = allocate(shape=(n,), dtype=np.uint32)
    try:
        entrada[:] = rng.randint(0, 2**32, size=n, dtype=np.uint32)
        salida[:] = 0
        inicio = time.perf_counter()
        # Primero la recepción: así la FIFO se vacía aunque los datos no quepan en ella
        dma.recvchannel.transfer(salida)
        dma.sendchannel.transfer(entrada)
        esperar(dma.sendchannel, "de envío")
        esperar(dma.recvchannel, "de recepción")
        segundos = time.perf_counter() - inicio
        return np.array_equal(entrada, salida), segundos
    finally:
        entrada.freebuffer()
        salida.freebuffer()


def main():
    dma = Overlay(BITSTREAM).axi_dma
    rng = np.random.RandomState(0)
    todo_bien = True
    for n in TAMANOS:
        bien, segundos = ida_y_vuelta(dma, n, rng)
        todo_bien &= bien
        print(f"{n:>9} palabras  {'OK   ' if bien else 'FALLO'}  "
              f"{segundos * 1e3:8.3f} ms  {4 * n / segundos / 1e6:7.1f} MB/s")
    print("PRUEBA SUPERADA" if todo_bien else "PRUEBA FALLIDA")
    return 0 if todo_bien else 1


if __name__ == "__main__":
    sys.exit(main())
