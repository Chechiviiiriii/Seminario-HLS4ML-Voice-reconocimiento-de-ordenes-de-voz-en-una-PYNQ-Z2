# Datos

- `speech_commands/`: **Google Speech Commands v0.02** (no se sube a Git). Cómo descargarlo: apartado 10 del [README principal](../README.md).
- `propios/<clase>/*.wav`: **grabaciones propias**, a 16 kHz, mono y de ~1 s. Todavía no se usan.
- `preparados/`: imágenes y respuestas que genera `training/prepare_data.py` (no se suben a Git).

## Datos preparados

Cada audio de 1 s se convierte en una imagen de 64 × 32 (64 instantes × 32 bandas Mel).

| Clase | Entrenamiento | Validación | Test |
|---|---|---|---|
| `go` | 6212 | 372 | 402 |
| `stop` | 6222 | 350 | 411 |
| `up` | 5896 | 350 | 425 |
| `down` | 6268 | 377 | 406 |
| `left` | 6074 | 352 | 412 |
| `right` | 6038 | 363 | 396 |
| `silencio` | 6118 | 361 | 409 |
| `desconocido` | 6136 | 371 | 404 |
| **Total** | **48964** | **2896** | **3265** |

- **Reparto:** el de las listas oficiales del dataset. Ninguna persona está en dos grupos.
- **Desconocido:** muestra al azar de las otras 29 palabras. `no` sale el triple, porque se parece a `go`.
- **Silencio:** trozos de 1 s de las grabaciones de ruido, con volumen al azar. Cada grupo usa un tramo distinto. Uno de cada diez es silencio total.
- **Aumento de datos:** solo en entrenamiento, cada audio se guarda dos veces: el original y una versión desplazada hasta 0,1 s, con otro volumen y con ruido de fondo.
