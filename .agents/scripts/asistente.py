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
    commands.add_parser("presentacion").add_argument("analysis", type=Path)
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
    organize.add_argument("--cotejo", type=Path)
    individual = commands.add_parser("incorporar", help="Trasladar un original confirmado desde la raíz.")
    individual.add_argument("archivo")
    individual.add_argument("sha256")
    individual.add_argument("caso")
    individual.add_argument("--cotejo", type=Path)
    registries = commands.add_parser("registros")
    registries.add_argument("consulta", type=Path)
    registries.add_argument("destino", type=Path)
    for operation in ("version-caso", "actuacion"):
        action = commands.add_parser(operation)
        action.add_argument("caso")
        if operation == "actuacion":
            action.add_argument("version")
            action.add_argument("datos", type=Path)
    commands.add_parser("estado-entrega").add_argument("casos", nargs="+")
    commands.add_parser("detalle").add_argument("caso")
    for operation in ("casos", "estadisticas"):
        query = commands.add_parser(operation)
        for field in ("buscar", "persona", "juzgado", "acta", "cargo", "estado", "resultado"):
            query.add_argument("--" + field)
        query.add_argument("--pendientes", choices=("sí", "no"))
        query.add_argument("--alertas", action="store_true")
        query.add_argument("--umbral", type=int, choices=(1, 3, 5, 10, 15), default=5)
        query.add_argument("--desde")
        query.add_argument("--hasta")
        if operation == "casos":
            query.add_argument("--pagina", type=int, default=1)
    commands.add_parser("simular")
    commands.add_parser("revertir")
    recovered = commands.add_parser("usar-restauracion")
    recovered.add_argument("destino", type=Path)
    recovered.add_argument("--confirmado", action="store_true")
    for operation in ("respaldar", "restaurar", "migrar", "cerrar-jornada"):
        copy = commands.add_parser(operation)
        copy.add_argument("respaldo", type=Path)
        if operation not in ("respaldar", "cerrar-jornada"):
            copy.add_argument("destino", type=Path)
    for operation in ("exportar", "paquete"):
        document = commands.add_parser(operation)
        document.add_argument("caso")
        document.add_argument("--version")
        if operation == "exportar":
            document.add_argument("formato", choices=("pdf", "docx"))
            document.add_argument("--fuente", default="descargo.md")
            document.add_argument("--borrador", action="store_true")
        else:
            document.add_argument("nombre")
            document.add_argument("adjuntos", nargs="+")
            document.add_argument("--confirmado", action="store_true")
    options = parser.parse_args(arguments)
    if options.operation == "estado-entrega":
        from motor.review import batch_readiness

        return batch_readiness(workspace(), options.casos)
    if options.operation in ("casos", "estadisticas", "detalle"):
        from motor.queries import detail, list_cases, statistics
        from estado_casos import parse_iso_date

        if options.operation == "detalle":
            return detail(workspace(), options.caso)
        for value in (options.desde, options.hasta):
            if value and not parse_iso_date(value):
                raise ValueError("Usá fechas válidas en formato AAAA-MM-DD.")
        if options.desde and options.hasta and options.desde > options.hasta:
            raise ValueError("El inicio del período debe preceder al fin.")
        query = list_cases if options.operation == "casos" else statistics
        return query(workspace(), vars(options))
    if options.operation in ("exportar", "paquete"):
        from motor.exports import export, bundle
        from motor.storage import inside

        space = workspace()
        folder = inside(space.cases, options.caso)
        if len(options.caso.split("/")) != 3:
            raise ValueError("Seleccioná una única acta.")
        with exclusive(space.private / "escritura.lock"):
            if options.version:
                from motor.events import revision

                if revision(folder) != options.version:
                    raise ValueError("El expediente cambió. Consultá el detalle antes de exportar.")
            if options.operation == "exportar":
                return export(folder, options.formato, options.fuente, options.borrador)
            return bundle(folder, options.nombre, options.adjuntos, not options.confirmado)
    if options.operation == "usar-restauracion":
        from motor import backups
        from motor.constants import PROGRAM

        if not options.confirmado:
            raise ValueError("Confirmá el uso de la copia restaurada antes de cambiar los datos activos.")
        backups.use_restored(PROGRAM, options.destino)
        return {"restauracion_activa": True}
    if options.operation in ("simular", "revertir", "respaldar", "restaurar", "migrar", "cerrar-jornada"):
        from motor import backups
        from motor.constants import PROGRAM
        from motor.terminal import maintenance

        if options.operation == "simular":
            return backups.preview(workspace())
        if options.operation == "revertir":
            backups.revert(PROGRAM)
            return {"ubicacion_anterior": True}
        if not sys.stdin.isatty():
            raise ValueError("Ingresá la contraseña en una terminal privada del equipo, nunca en el chat.")
        with maintenance(options.operation) as password:
            if options.operation == "cerrar-jornada":
                from motor.retention import close_day

                return close_day(workspace(), options.respaldo, password)
            if options.operation == "restaurar":
                return backups.restore(options.respaldo, options.destino, password)
            if options.operation == "migrar":
                return backups.migrate(PROGRAM, options.destino, options.respaldo, password)
            return backups.backup(workspace(), options.respaldo, password)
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
    if options.operation in ("lote", "archivar", "incorporar"):
        from motor.batches import archive, incorporate, inventory, totals

        if options.operation == "lote":
            report = inventory(workspace(), options.nombre, options.archivos or None, not options.sin_ocr)
            return totals(report)
        from motor.storage import read_json

        confirmations = read_json(options.cotejo) if options.cotejo else {}
        if not isinstance(confirmations, dict) or not all(
            isinstance(item, dict) for item in confirmations.values()
        ):
            raise ValueError("Revisá el formato del cotejo por página.")
        if options.operation == "incorporar":
            incorporate(workspace(), options.archivo, options.sha256, options.caso, confirmations)
            return {"archivado": True}
        result = archive(
            workspace(),
            options.nombre,
            options.archivo,
            options.sha256,
            options.asociaciones,
            options.origen,
            confirmations=confirmations,
        )
        return {"archivado": bool(result.get("destino"))}
    if options.operation == "ubicacion":
        return {"datos": str(workspace().root)}
    if options.operation == "huella":
        return {"huella": digest(options.file)}
    if options.operation == "aprobar":
        with exclusive(workspace().private / "escritura.lock"):
            return approve(options.file)
    if options.operation == "presentacion":
        from motor.presentacion import instructions

        return instructions(read_front_matter(options.analysis))
    return asdict(select(catalog(), read_front_matter(options.analysis)))


def main():
    try:
        print(json.dumps(execute(), ensure_ascii=False, indent=2))
    except (KeyboardInterrupt, EOFError):
        print("Operación interrumpida. Comprobá el estado antes de reintentar.", file=sys.stderr)
        return 130
    except (ValueError, OSError, RuntimeError) as error:
        detail = error.strerror if isinstance(error, OSError) else str(error)
        print(f"No se completó la operación local. {detail}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
