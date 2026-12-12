"""Ejercicio independiente con dos artefactos reales del mismo canal y datos descartables."""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from motor.release import Installation, PLATFORM, RUNTIME_PATH
from motor.storage import digest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from recorrido import exercise_chat_commands


def exercise(first, second, public_key):
    with tempfile.TemporaryDirectory() as directory:
        installation = Installation(Path(directory), public_key)
        first_info = installation.install(first)
        space = installation.space
        original = space.root / "ejemplo.txt"
        original.write_bytes(b"Original sintetico")
        checksum = digest(original)
        second_info = installation.install(second)
        if first_info["version"] == second_info["version"]:
            raise ValueError("El ensayo requiere versiones distintas.")
        executable = installation.active / RUNTIME_PATH[PLATFORM]
        result = subprocess.run(
            [str(executable), "-B", ".agents/scripts/asistente.py", "ubicacion"],
            cwd=installation.active,
            check=True,
            capture_output=True,
        )
        if Path(json.loads(result.stdout)["datos"]) != space.root:
            raise ValueError("El chat no ve la ubicación original.")
        commands = exercise_chat_commands(installation.active, executable, space.root)
        installation.rollback(True)
        if installation.active.name != first_info["version"] or digest(original) != checksum:
            raise ValueError("No se conservó el estado anterior.")
        installation.uninstall()
        if installation.active or digest(original) != checksum:
            raise ValueError("Falló la preservación de la copia privada.")
        return {
            "recorrido": commands,
            "instalada": first_info["version"],
            "actualizada": second_info["version"],
            "reversion": True,
            "desinstalacion": True,
            "original_intacto": True,
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inicial", type=Path)
    parser.add_argument("siguiente", type=Path)
    parser.add_argument("clave_publica")
    args = parser.parse_args()
    print(json.dumps(exercise(args.inicial, args.siguiente, args.clave_publica)))
