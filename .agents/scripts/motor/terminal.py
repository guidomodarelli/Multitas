"""Progreso de mantenimiento interactivo. La salida estándar se reserva para JSON."""

import os
import sys
import time
from contextlib import contextmanager
from getpass import getpass
from itertools import cycle
from threading import Event, Thread

ACCENT = "1;36"
SUCCESS = "1;32"
ERROR = "1;31"
FRAMES = ("◐", "◓", "◑", "◒")
INTERVAL = 0.15
HIDE = "\033[?25l"
SHOW = "\033[?25h"
CLEAR = "\r\033[K"


def color_supported(stream, environment):
    return (
        stream.isatty()
        and "NO_COLOR" not in environment
        and environment.get("TERM", "") not in ("", "dumb")
        and not environment.get("CI")
    )


def label(text, style, color):
    return f"\033[{style}m{text}\033[0m" if color else text


@contextmanager
def maintenance(operation, stream=None, environment=None):
    stream = stream or sys.stderr
    color = color_supported(stream, os.environ if environment is None else environment)
    print(label(f"Multitas · {operation}", ACCENT, color), file=stream)
    print("[1/2] Verificar la contraseña privada", file=stream)
    password = getpass("Contraseña del respaldo: ")
    if operation != "restaurar" and getpass("Repetí la contraseña: ") != password:
        raise ValueError("Las contraseñas no coinciden.")
    print(label("✓ Contraseña ingresada", SUCCESS, color), file=stream)
    print("[2/2] Procesar archivos y comprobar huellas", file=stream)
    stopped = Event()

    def animate():
        start = time.monotonic()
        for frame in cycle(FRAMES):
            if stopped.wait(INTERVAL):
                return
            print(
                CLEAR + label(frame, ACCENT, color) + f" Verificando · {time.monotonic() - start:.0f} s",
                end="",
                file=stream,
                flush=True,
            )

    if color:
        print(HIDE, end="", file=stream, flush=True)
        thread = Thread(target=animate, daemon=True)
        thread.start()
    try:
        yield password
    finally:
        if color:
            stopped.set()
            thread.join()
            print(CLEAR + SHOW, end="", file=stream, flush=True)
    print(label("✓ Operación verificada", SUCCESS, color), file=stream)
