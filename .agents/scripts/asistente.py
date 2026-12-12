"""Interfaz interna, compartida por las skills de ambos agentes."""

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from motor.storage import digest, read_front_matter, workspace
from motor.locking import exclusive
from motor.review import approve
from motor.territories import catalog, select


def execute(arguments=None):
    parser = argparse.ArgumentParser(description="Operaciones locales del asistente de descargos.")
    commands = parser.add_subparsers(dest="operation", required=True)
    commands.add_parser("ubicacion")
    commands.add_parser("alcance").add_argument("analysis", type=Path)
    for operation in ("huella", "aprobar"):
        commands.add_parser(operation).add_argument("file", type=Path)
    options = parser.parse_args(arguments)
    if options.operation == "ubicacion":
        return {"datos": str(workspace().root)}
    if options.operation == "huella":
        return {"huella": digest(options.file)}
    if options.operation == "aprobar":
        with exclusive(workspace().private / "escritura.lock"):
            return approve(options.file)
    return asdict(select(catalog(), read_front_matter(options.analysis)))


def main():
    try:
        print(json.dumps(execute(), ensure_ascii=False, indent=2))
    except (ValueError, OSError, RuntimeError) as error:
        detail = error.strerror if isinstance(error, OSError) else str(error)
        print(f"No se completó la operación local. {detail}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
