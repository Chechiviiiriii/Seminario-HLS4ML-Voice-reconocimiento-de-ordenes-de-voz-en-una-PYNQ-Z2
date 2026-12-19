"""Lista CERRADA de acciones. Nunca se ejecuta texto arbitrario recibido por la red."""

ACTIONS = {
    # "terminal": lambda: ...,   # subprocess
    # "gmail": lambda: ...,      # webbrowser.open("https://mail.google.com")
    # "saludo": lambda: ...,     # pyautogui.write("Hola")
}


def run(command: str):
    action = ACTIONS.get(command)
    if action is None:
        return  # orden desconocida: se ignora
    action()
