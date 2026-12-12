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
    batch = commands.add_parser("lote")
    batch.add_argument("nombre")
    batch.add_argument("archivos", nargs="*", type=Path)
    batch.add_argument("--sin-ocr", action="store_true")
    organize = commands.add_parser("archivar")
    organize.add_argument("nombre")
    organize.add_argument("archivo")
    organize.add_argument("sha256")
    organize.add_argument("asociaciones", type=json.loads)
    organize.add_argument("--origen", type=Path)
    registries = commands.add_parser("registros")
    registries.add_argument("consulta", type=Path)
    registries.add_argument("destino", type=Path)
    for operation in ("version-caso", "actuacion"):
        action = commands.add_parser(operation)
        action.add_argument("caso")
        if operation == "actuacion":
            action.add_argument("version")
            action.add_argument("datos", type=Path)
    options = parser.parse_args(arguments)
    if options.operation in ("version-caso", "actuacion"):
        from motor.events import revision, add_event
        from motor.storage import inside, read_json
        if options.operation == "version-caso":
            return {"version": revision(inside(workspace().cases, options.caso))}
        add_event(workspace(), options.caso, read_json(options.datos), options.version)
        return {"registrado": True}
    if options.operation == "registros":
        from motor.registries import registry_report
        from motor.storage import read_json, write_json
        if options.destino.exists() or not options.destino.resolve().is_relative_to(workspace().private):
            raise ValueError("Elegí un registro nuevo dentro de la carpeta privada.")
        results = registry_report(read_json(options.consulta))
        write_json(options.destino, results)
        return {item["tipo"]: item["estado"] for item in results}
    if options.operation in ("lote", "archivar"):
        from motor.batches import archive, inventory
        if options.operation == "lote":
            report = inventory(workspace(), options.nombre, options.archivos or None, not options.sin_ocr)
            return {key: report[key] for key in ("archivos", "actas", "duplicados", "errores")}
        result = archive(workspace(), options.nombre, options.archivo, options.sha256, options.asociaciones, options.origen)
        return {"archivado": bool(result.get("destino"))}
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
