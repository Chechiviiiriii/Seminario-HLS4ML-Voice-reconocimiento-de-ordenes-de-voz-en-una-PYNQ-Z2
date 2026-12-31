# HLS4ML-Voice: reconocimiento de órdenes de voz en una PYNQ-Z2

Trabajo final de **Sistemas Electrónicos Integrados** (Máster en Ingeniería de Telecomunicación, UGR) · Grupo **T11** · Tema **HLS4ML**

Autores: José María Funes Jiménez · Jesús Mateo Ríos

> Repositorio: https://github.com/Chechiviiiriii/Seminario-HLS4ML-Voice-reconocimiento-de-ordenes-de-voz-en-una-PYNQ-Z2

---

## 1. Descripción

Reconocedor de órdenes de voz que corre en la FPGA de una **PYNQ-Z2** (Zynq-7020). Una CNN pequeña, entrenada en el PC y convertida a hardware con **hls4ml**, clasifica fragmentos de audio de 1 s. La orden detectada se envía al PC, que ejecuta la acción correspondiente. La aplicación de ejemplo es un **mando por voz para presentaciones**:

| Nº | Clase | Acción en el PC |
|---|---|---|
| 0 | `go` | Empezar la presentación |
| 1 | `stop` | Salir de la presentación |
| 2 | `up` | Subir el volumen |
| 3 | `down` | Bajar el volumen |
| 4 | `left` | Diapositiva anterior |
| 5 | `right` | Diapositiva siguiente |
| 6 | `silencio` | Ninguna |
| 7 | `desconocido` | Mensaje en pantalla pidiendo repetir |

El número es la posición en la salida de la red. El orden se define solo en [`training/clases.py`](training/clases.py).

El tutorial de hls4ml clasifica datos tabulares de física de partículas con un MLP. Este proyecto usa la misma herramienta con **audio real**, una **CNN sobre espectrogramas log-Mel** y un **sistema completo PS + PL** (audio → ARM → FPGA → PC).

## 2. Objetivos

1. Entrenar una CNN cuantizada (QKeras) que reconozca 6 órdenes más las clases `silencio` y `desconocido`.
2. Convertirla a un IP de hardware con hls4ml (backend de **Vitis**) y analizar el compromiso entre precisión, latencia y recursos al variar la cuantización y el `ReuseFactor`.
3. Integrar el IP en Vivado con el procesador Zynq y un DMA, y generar el bitstream para la PYNQ-Z2.
4. Capturar audio por la entrada de audio (jack de 3,5 mm) de la placa, calcular el espectrograma en el ARM e inferir en la FPGA.
5. Enviar la orden detectada al PC (UART o red) y ejecutar acciones de una lista cerrada.
6. Documentar todo de forma reproducible (este repositorio) y presentarlo.

## 3. Arquitectura

```
 PC (entrenar y convertir)                  PYNQ-Z2                                 PC (acciones)
┌──────────────────────────┐   bitstream  ┌────────────────────────────────┐  UART  ┌──────────────────┐
│ Speech Commands + audios │ ───────────► │ Jack audio → ARM (log-Mel)     │ ─────► │ listener.py      │
│ propios → QKeras → hls4ml│   + .hwh     │      │ DMA                      │ o red  │ actions.py       │
│ (backend Vitis) → IP     │              │      ▼                          │        │ (lista cerrada)  │
└──────────────────────────┘              │ IP hls4ml (CNN) en la FPGA (PL) │        └──────────────────┘
                                          └────────────────────────────────┘
```

## 4. Estructura del repositorio

```
.
├── README.md              # Este documento
├── requirements.txt       # Dependencias de Python
├── .gitignore
├── docs/                  # Diagrama, resultados y presentación
├── data/                  # Datos (el dataset completo no se sube) y grabaciones propias
├── training/              # PC: espectrogramas, datos, entrenamiento con QKeras y evaluación
│   └── models/            # Modelo entrenado
├── hls/                   # Conversión con hls4ml y barrido de cuantización/ReuseFactor
│   └── reports/           # Informes de síntesis (latencia y recursos)
├── vivado/                # Block design (Zynq + IP + DMA), constraints y bitstream final
├── board/                 # Código que corre en la PYNQ-Z2 (captura, espectrograma, inferencia, envío)
└── pc_actions/            # Script del PC que recibe la orden y ejecuta la acción
```

Los proyectos generados por Vivado, Vitis y hls4ml **no se versionan**. Se crean fuera del repositorio (en Windows, `C:\hls4ml-build`, porque Vivado falla con rutas largas) y este repositorio explica cómo volver a crearlos. Ver [`.gitignore`](.gitignore).

## 5. Pasos a realizar

### Fase 0 · Preparación (esta semana)
- [x] Confirmar con Francisco la propuesta, el uso de la PYNQ-Z2 y si podemos llevárnosla en Navidad.
- [ ] Comprobar en nuestros PCs las versiones de Vivado/Vitis y de Python/TensorFlow/hls4ml.
- [x] Decidir las órdenes y el idioma: `go`, `stop`, `up`, `down`, `left`, `right`, en inglés.
- [x] Crear el repositorio y acordar el reparto de tareas.

### Fase 1 · Modelo y conversión (PC)
- [x] Descargar Google Speech Commands (`data/`).
- [x] Convertir el audio en un espectrograma log-Mel de 64 × 32 (`training/features.py`).
- [x] Preparar los datos de entrenamiento, validación y test (`training/prepare_data.py`).
- [ ] Grabar audios propios y añadirlos a los datos.
- [ ] Entrenar una CNN cuantizada con QKeras (`training/train.py`) y evaluarla (`training/evaluate.py`).
- [ ] Convertir con hls4ml, simular (C-sim) y sintetizar (`hls/convert.py`).
- [ ] Barrido de cuantización y `ReuseFactor` (`hls/sweep.py`) y tabla de resultados en `docs/resultados.md`.

### Fase 2 · Integración en la placa
- [ ] Block design en Vivado: Zynq PS + IP hls4ml + DMA (pasos en `vivado/README.md`), como en las prácticas 3, 4 y 7.
- [ ] Generar el bitstream y el `.hwh`, y cargarlo desde la placa.
- [ ] Probar la inferencia con audios grabados (`board/inference.py`).

### Fase 3 · Audio en vivo
- [ ] Capturar audio por la entrada jack (`board/audio_capture.py`).
- [ ] Espectrograma en el ARM con el mismo `training/features.py` del entrenamiento.
- [ ] Probar la ganancia de la entrada de línea y ajustar el umbral de detección.

### Fase 4 · Acciones en el PC
- [ ] Enviar la orden por UART o red (`board/send_command.py`).
- [ ] Receptor y acciones de una lista cerrada (`pc_actions/`). Nunca se ejecuta texto arbitrario recibido por la red.

### Fase 5 · Cierre
- [ ] Completar `docs/resultados.md` y el tutorial de instalación y uso en este README.
- [ ] Presentación de 10 min + 5 min de preguntas, con la URL del repositorio en la primera diapositiva.
- [ ] Comprobar que hay commits de los dos autores.

> Cada fase es un entregable válido: si una falla, lo anterior sigue contando como trabajo.

## 6. Reparto

| | Jesús: modelo y conversión (sin placa) | José María: hardware y placa |
|---|---|---|
| **1. Base** | Dataset y espectrograma (`training/features.py`): ~6 h | Diseño en Vivado con Zynq y DMA, probado con un IP sencillo: ~8 h |
| **2. Núcleo** | Entrenar y evaluar la CNN cuantizada: ~7 h | Integrar el IP de la red y generar el bitstream: ~6 h |
| **3. Conversión y audio** | Conversión con hls4ml y síntesis: ~6 h | Bloque de audio, captura y paso de 48 a 16 kHz: ~8 h |
| **4. Análisis y medidas** | Barrido de cuantización y ReuseFactor: ~5 h | Inferencia por DMA y latencia de FPGA frente a ARM: ~5 h |
| **5. Extra** | Código del espectrograma para la placa y acciones del PC: ~4 h | Envío de la orden al PC: ~1 h |
| **Total orientativo** | **~28 h** | **~28 h** |

## 7. Calendario

| Fecha | Hito |
|---|---|
| Sáb 19 dic | Propuesta enviada a Francisco |
| Hasta ~23 dic | Fase 1 en marcha (modelo y conversión) |
| Navidad | Fases 2 y 3 (si podemos tener la placa) |
| ~10 ene | Fase 4 y medidas terminadas |
| **Mar 19 ene, 18:30-20:30, aula 1.5** | **Presentación** |
| **Vie 22 ene, 13:00** | **Cierre de la entrega en PRADO** |

## 8. Requisitos

- PYNQ-Z2 con imagen PYNQ, microSD (≥ 16 GB), cable micro-USB y cable Ethernet.
- Cable de audio jack 3,5 mm para la entrada de la placa (entrada de línea), o auriculares con micro en la toma HP/MIC. Por probar.
- PC con Vivado/Vitis 2024.2 y Python 3.11 con las versiones de `requirements.txt`. hls4ml se prueba en Linux: usar WSL2 o una máquina virtual si hace falta.

## 9. Riesgos y mitigación

| Riesgo | Mitigación |
|---|---|
| El flujo de despliegue de hls4ml para PYNQ-Z2 está pensado para Vivado HLS 2020.1 | Backend de Vitis e integración manual en Vivado (Zynq + DMA) |
| La Zynq-7020 es pequeña | Red reducida, cuantización agresiva y `ReuseFactor` alto |
| La entrada de audio es de línea | Reproducir desde móvil o PC, o usar unos auriculares con micro; probar pronto |
| Poco tiempo (Navidad) | Trabajo por fases con entregables independientes |

## 10. Tutorial de instalación y uso

### 1. Entorno de Python

Con Anaconda, desde la carpeta del repositorio:

```
conda create -n voz python=3.11
conda activate voz
pip install -r requirements.txt
```

Las versiones están fijadas a propósito: con las más recientes, hls4ml no puede convertir los modelos de QKeras.

### 2. Datos

Descargar el dataset (2,3 GB) y descomprimirlo en `data/speech_commands/`. En Git Bash o Linux:

```bash
curl -L -o speech_commands.tar.gz https://storage.googleapis.com/download.tensorflow.org/data/speech_commands_v0.02.tar.gz
mkdir -p data/speech_commands
tar -xzf speech_commands.tar.gz -C data/speech_commands
```

Y convertir los audios en imágenes, que se guardan en `data/preparados/`:

```
python training/prepare_data.py
```

El contenido de cada grupo se explica en [`data/README.md`](data/README.md).

### Siguientes pasos

_(Completar al terminar cada fase: cómo entrenar, cómo convertir, cómo generar el bitstream, cómo cargarlo en la placa y cómo lanzar el script del PC.)_

## 11. Referencias

- hls4ml: https://fastmachinelearning.org/hls4ml/
- Tutorial de hls4ml (parte 7, despliegue en PYNQ-Z2): https://fastmachinelearning.org/hls4ml-tutorial/part7a_bitstream.html
- Google Speech Commands: P. Warden, *Speech Commands: A Dataset for Limited-Vocabulary Speech Recognition*, 2018. https://arxiv.org/abs/1804.03209
