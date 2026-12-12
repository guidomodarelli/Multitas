"""Probar solo en la copia descartable con el intérprete que preparó el agente."""
import json
from pathlib import Path
import subprocess
import sys

from recorrido import exercise_chat_commands
from motor.backups import inventory
from motor.storage import Workspace


if __name__ == "__main__":
    program = Path.cwd().resolve()
    data = Path.home() / ".margen/datos"
    if not (program / ".agents/proyecto.json").is_file() or not (Path.home() / "perfil-sintetico").is_file():
        raise RuntimeError("El ensayo necesita una copia ZIP y un perfil descartable.")
    record = Path.home() / "prueba.json"
    if sys.argv[1:] == ["--reabrir"]:
        result = subprocess.check_output(
            [sys.executable, "-B", ".agents/scripts/asistente.py", "casos"], cwd=program, timeout=30,
        )
        if json.loads(result)["total"] != 1 or json.loads(record.read_bytes()) != inventory(Workspace(data)):
            raise RuntimeError("La segunda copia no conserva el expediente completo de la primera.")
        print(json.dumps({"reapertura": True, "expedientes": 1, "huellas_intactas": True}))
    else:
        print(json.dumps(exercise_chat_commands(program, Path(sys.executable), data)))
        record.write_text(json.dumps(inventory(Workspace(data))), encoding="utf-8")
