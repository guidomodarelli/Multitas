"""Probar solo en la copia descartable con el intérprete que preparó el agente."""
import json
from pathlib import Path
import sys

from recorrido import exercise_chat_commands


if __name__ == "__main__":
    program = Path.cwd().resolve()
    data = Path.home() / ".margen/datos"
    if not (program / ".agents/proyecto.json").is_file() or not (Path.home() / "perfil-sintetico").is_file():
        raise RuntimeError("El ensayo necesita una copia ZIP y un perfil descartable.")
    print(json.dumps(exercise_chat_commands(program, Path(sys.executable), data)))
