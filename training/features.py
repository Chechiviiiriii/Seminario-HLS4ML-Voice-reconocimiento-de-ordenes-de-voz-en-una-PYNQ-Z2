"""Convierte 1 segundo de audio en la imagen que recibe la red: un espectrograma log-Mel.

    entra: 16.000 números (1 s de audio a 16 kHz)
    sale:  una imagen de 64 x 32 (64 instantes de tiempo x 32 bandas de frecuencia)

Este mismo archivo se usa en el PC para entrenar y en la placa para reconocer. Si las dos
imágenes no se calculan igual, la red falla aunque esté bien entrenada. Por eso solo
necesita numpy, que también está en la PYNQ-Z2.
"""

import numpy as np

FS = 16000          # medidas de audio por segundo
N_MUESTRAS = 16000  # 1 segundo
N_FFT = 512         # tamaño de cada trozo de audio (32 ms)
SALTO = 250         # distancia entre el inicio de un trozo y el del siguiente (15,6 ms)
N_TIEMPOS = 64      # alto de la imagen: trozos de tiempo
N_BANDAS = 32       # ancho de la imagen: bandas de frecuencia
F_MIN = 50.0        # por debajo hay sobre todo zumbido eléctrico (Hz)
F_MAX = 7600.0      # por encima casi no hay voz en estas grabaciones (Hz)

# Media y desviación típica de las imágenes, medidas con audios de entrenamiento.
# Sirven para que los valores queden alrededor de 0, que es como mejor aprende la red.
MEDIA = -1.84
DESVIACION = 1.44


def _hz_a_mel(f):
    """Pasa de hercios a Mel, una escala que imita cómo distingue los tonos el oído."""
    return 2595.0 * np.log10(1.0 + f / 700.0)


def _mel_a_hz(m):
    return 700.0 * (10.0 ** (m / 2595.0) - 1.0)


def _crear_filtros():
    """Matriz de 257 x 32 que agrupa las 257 frecuencias de la FFT en 32 bandas.

    Cada banda es un triángulo: cuenta más la frecuencia del centro que las de los lados.
    Las bandas son estrechas en los graves y anchas en los agudos.
    """
    frecuencias = np.arange(N_FFT // 2 + 1) * FS / N_FFT
    # Puntos separados por igual en Mel; en hercios están cada vez más lejos.
    puntos = _mel_a_hz(np.linspace(_hz_a_mel(F_MIN), _hz_a_mel(F_MAX), N_BANDAS + 2))
    filtros = np.zeros((len(frecuencias), N_BANDAS))
    for b in range(N_BANDAS):
        izquierda, centro, derecha = puntos[b], puntos[b + 1], puntos[b + 2]
        subida = (frecuencias - izquierda) / (centro - izquierda)
        bajada = (derecha - frecuencias) / (derecha - centro)
        filtros[:, b] = np.maximum(0.0, np.minimum(subida, bajada))
    return filtros


# Se calculan una sola vez, al importar el archivo.
_FILTROS = _crear_filtros()
# Ventana de Hann: baja el volumen en los bordes de cada trozo para que el corte
# brusco no añada frecuencias que no estaban en el audio.
_VENTANA = 0.5 - 0.5 * np.cos(2.0 * np.pi * np.arange(N_FFT) / N_FFT)


def ajustar_duracion(audio):
    """Deja el audio en 1 s justo: recorta lo que sobra o rellena con ceros."""
    audio = audio[:N_MUESTRAS]
    return np.pad(audio, (0, N_MUESTRAS - len(audio)), mode="constant")


def espectrograma(audio, normalizar=True):
    """Devuelve la imagen log-Mel (64 x 32) de un audio mono a 16 kHz.

    El audio puede venir en enteros de 16 bits (un .wav normal) o en decimales de -1 a 1.
    """
    audio = np.asarray(audio)
    if audio.ndim != 1:
        raise ValueError("el audio debe tener un solo canal (mono)")
    if audio.dtype == np.int16:
        audio = audio / 32768.0
    elif not np.issubdtype(audio.dtype, np.floating):
        raise ValueError("el audio debe ser int16 o decimal, no %s" % audio.dtype)
    audio = ajustar_duracion(audio)

    # 1. Un poco de silencio al principio y al final, para que salgan 64 trozos justos.
    relleno = ((N_TIEMPOS - 1) * SALTO + N_FFT - N_MUESTRAS) // 2
    audio = np.pad(audio, relleno, mode="constant")

    # 2. Cortar en 64 trozos de 512 números que se solapan.
    inicios = np.arange(N_TIEMPOS) * SALTO
    trozos = audio[inicios[:, None] + np.arange(N_FFT)]

    # 3. Energía de cada frecuencia en cada trozo (257 frecuencias).
    energia = np.abs(np.fft.rfft(trozos * _VENTANA, axis=1)) ** 2

    # 4. Agrupar las 257 frecuencias en 32 bandas Mel.
    bandas = energia.dot(_FILTROS)

    # 5. Logaritmo, para que se vean también los sonidos flojos.
    #    El 1e-3 evita calcular log(0) y marca el nivel que se considera silencio.
    imagen = np.log10(bandas + 1e-3)

    # 6. Centrar los valores alrededor de 0.
    if normalizar:
        imagen = (imagen - MEDIA) / DESVIACION
    return imagen.astype(np.float32)
