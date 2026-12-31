"""Prepara los datos: convierte miles de audios en imágenes listas para entrenar.

    Lee:    data/speech_commands/   (el dataset descargado)
    Guarda: data/preparados/        (imágenes X_*.npy y respuestas correctas y_*.npy)

Solo hay que ejecutarlo una vez, o de nuevo si cambian las clases o features.py.
"""

import wave
from pathlib import Path

import numpy as np

from clases import CLASES, ORDENES
from features import FS, N_MUESTRAS, ajustar_duracion, espectrograma

RAIZ = Path(__file__).resolve().parent.parent
DATASET = RAIZ / "data" / "speech_commands"
SALIDA = RAIZ / "data" / "preparados"
GRUPOS = ["entrenamiento", "validacion", "test"]

# Palabras que se parecen a una orden: salen más veces en "desconocido" para que la red
# aprenda a no confundirlas ("no" suena casi como "go").
PARECIDAS = {"no": 3}

# Parte de cada grabación de ruido que usa cada grupo, para que no compartan sonidos.
TRAMOS_RUIDO = {"entrenamiento": (0.0, 0.8), "validacion": (0.8, 0.9), "test": (0.9, 1.0)}

azar = np.random.default_rng(0)  # siempre los mismos "números al azar": resultado repetible


# ---------------------------------------------------------------- Leer el dataset

def leer_wav(archivo):
    """Devuelve el audio como decimales entre -1 y 1."""
    with wave.open(str(archivo)) as w:
        if (w.getframerate(), w.getnchannels(), w.getsampwidth()) != (FS, 1, 2):
            raise ValueError(f"{archivo} no es un audio mono de 16 kHz y 16 bits")
        datos = w.readframes(w.getnframes())
    return np.frombuffer(datos, dtype=np.int16) / 32768.0


def repartir_archivos():
    """Devuelve archivos[grupo][palabra], según las listas del dataset.

    Las listas garantizan que ninguna persona esté en dos grupos a la vez.
    """
    validacion = set((DATASET / "validation_list.txt").read_text().split())
    test = set((DATASET / "testing_list.txt").read_text().split())
    archivos = {grupo: {} for grupo in GRUPOS}
    for carpeta in sorted(DATASET.iterdir()):
        if not carpeta.is_dir() or carpeta.name.startswith("_"):
            continue
        for grupo in GRUPOS:
            archivos[grupo][carpeta.name] = []
        for wav in sorted(carpeta.glob("*.wav")):
            nombre = f"{carpeta.name}/{wav.name}"
            grupo = "validacion" if nombre in validacion else "test" if nombre in test else "entrenamiento"
            archivos[grupo][carpeta.name].append(wav)
    return archivos


# ---------------------------------------------------------------- Clases especiales

def elegir_desconocidos(por_palabra, cantidad):
    """Elige al azar audios de las palabras que no son órdenes, repartidos entre todas."""
    otras = [p for p in por_palabra if p not in ORDENES]
    pesos = {p: PARECIDAS.get(p, 1) for p in otras}
    elegidos = []
    for palabra in otras:
        n = round(cantidad * pesos[palabra] / sum(pesos.values()))
        n = min(n, len(por_palabra[palabra]))
        elegidos += list(azar.choice(por_palabra[palabra], n, replace=False))
    return elegidos


def trozo_de_ruido(ruidos, grupo):
    """Recorta 1 segundo al azar de una de las grabaciones de ruido."""
    ruido = ruidos[azar.integers(len(ruidos))]
    desde, hasta = TRAMOS_RUIDO[grupo]
    inicio = azar.integers(int(desde * len(ruido)), int(hasta * len(ruido)) - N_MUESTRAS)
    return ruido[inicio:inicio + N_MUESTRAS]


def crear_silencio(ruidos, grupo):
    """Ruido de fondo con volumen al azar. Uno de cada diez es silencio total."""
    if azar.random() < 0.1:
        return np.zeros(N_MUESTRAS)
    return trozo_de_ruido(ruidos, grupo) * azar.uniform(0.0, 1.0)


# ---------------------------------------------------------------- Variaciones

def variar(audio, ruidos):
    """Versión modificada de un audio: desplazado, con otro volumen y con ruido de fondo."""
    audio = ajustar_duracion(audio)
    salto = azar.integers(-1600, 1601)  # hasta 0,1 s antes o después
    movido = np.zeros(N_MUESTRAS)
    if salto >= 0:
        movido[salto:] = audio[:N_MUESTRAS - salto]
    else:
        movido[:salto] = audio[-salto:]
    volumen = azar.uniform(0.3, 1.5)
    ruido = trozo_de_ruido(ruidos, "entrenamiento") * azar.uniform(0.0, 0.1)
    return np.clip(movido * volumen + ruido, -1.0, 1.0)


# ---------------------------------------------------------------- Programa principal

def preparar_grupo(grupo, por_palabra, ruidos):
    """Devuelve las imágenes de un grupo y el número de clase de cada una."""
    entrenar = grupo == "entrenamiento"
    # Silencio y desconocido tendrán tantos audios como una orden normal.
    cantidad = round(np.mean([len(por_palabra[p]) for p in ORDENES]))
    imagenes, respuestas = [], []

    for numero, clase in enumerate(CLASES):
        if clase == "silencio":
            nuevas = [espectrograma(crear_silencio(ruidos, grupo))
                      for _ in range(cantidad * (2 if entrenar else 1))]
        else:
            if clase == "desconocido":
                archivos = elegir_desconocidos(por_palabra, cantidad)
            else:
                archivos = por_palabra[clase]
            nuevas = []
            for archivo in archivos:
                audio = leer_wav(archivo)
                nuevas.append(espectrograma(audio))
                if entrenar:  # solo se modifican los de entrenamiento
                    nuevas.append(espectrograma(variar(audio, ruidos)))
        imagenes += nuevas
        respuestas += [numero] * len(nuevas)
        print(f"  {clase:<12} {len(nuevas):>6} imágenes")

    # float16 ocupa la mitad que float32 y aquí la precisión sobra
    x = np.array(imagenes, dtype=np.float16)
    y = np.array(respuestas, dtype=np.uint8)
    orden = azar.permutation(len(y))  # se barajan, para no entrenar una clase detrás de otra
    return x[orden], y[orden]


def main():
    if not (DATASET / "testing_list.txt").exists():
        raise SystemExit(f"No encuentro el dataset en {DATASET}")
    SALIDA.mkdir(parents=True, exist_ok=True)
    print("Buscando los audios...")
    archivos = repartir_archivos()
    ruidos = [leer_wav(r) for r in sorted((DATASET / "_background_noise_").glob("*.wav"))]
    for grupo in GRUPOS:
        print(f"\n{grupo.upper()}")
        x, y = preparar_grupo(grupo, archivos[grupo], ruidos)
        np.save(SALIDA / f"X_{grupo}.npy", x)
        np.save(SALIDA / f"y_{grupo}.npy", y)
        print(f"  {'TOTAL':<12} {len(y):>6}   {x.shape}")
    print(f"\nListo. Guardado en {SALIDA}")


if __name__ == "__main__":
    main()
