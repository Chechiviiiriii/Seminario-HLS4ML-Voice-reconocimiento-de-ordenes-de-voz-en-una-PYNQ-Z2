"""Las 8 respuestas de la red, en el orden de sus 8 salidas.

Este es el único sitio donde se define el orden. El entrenamiento, la placa y el PC
deben importarlo de aquí: si alguno usara otro orden, se ejecutarían acciones cambiadas.
"""

ORDENES = ["go", "stop", "up", "down", "left", "right"]
CLASES = ORDENES + ["silencio", "desconocido"]
