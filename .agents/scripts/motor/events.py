"""Actuaciones, prueba de presentación y resoluciones. Una revisión evita pisar ediciones simultáneas."""

import hashlib
import json
import re
from datetime import date

from .constants import ANALYSIS, BRIEF, CONTROL_FILE
from .locking import exclusive
from .storage import atomic_write, digest, inside, read_front_matter

OUTCOMES = {"acogido", "rechazado", "omitido", "indeterminado"}
RESULTS = {"favorable", "parcial", "desfavorable", "indeterminado"}
EVENT_FIELDS = {
    "presentacion": ("fecha", "medio"),
    "resolucion": ("fecha", "autoridad", "documento", "resultado", "planteos", "accion", "dispositivo"),
    "recurso": ("fecha", "medio", "fundamento", "autoridad"),
    "cierre": ("fecha", "motivo"),
}
EVENT_STATES = {
    "presentacion": "pendiente-resolucion",
    "resolucion": "en-recurso",
    "recurso": "pendiente-resolucion",
    "cierre": "resuelto",
}
EVENT_DATES = {
    "presentacion": "fecha_presentacion",
    "resolucion": "fecha_resolucion",
    "recurso": "fecha_recurso",
}


def revision(folder):
    checksum = hashlib.sha256()
    for path in sorted(folder.iterdir()):
        if path.is_file() and not path.is_symlink():
            checksum.update(path.name.encode("utf-8"))
            checksum.update(digest(path).encode("ascii"))
    return checksum.hexdigest()


def evidence(folder, name):
    path = inside(folder, name)
    if path.parent != folder.resolve() or not path.is_file() or name in {ANALYSIS, CONTROL_FILE}:
        raise ValueError("La constancia debe pertenecer a este expediente.")
    return digest(path)


def validate_event(folder, event):
    kind = event.get("tipo")
    if kind not in EVENT_FIELDS or not all(event.get(key) for key in EVENT_FIELDS[kind]):
        raise ValueError("Completar los datos requeridos para la actuación.")
    when = date.fromisoformat(event["fecha"])
    if when > date.today():
        raise ValueError("La fecha de la actuación es futura.")
    result = {"tipo": kind, **{key: event[key] for key in EVENT_FIELDS[kind]}}
    if kind in ("presentacion", "recurso"):
        result["estado_cargo"] = "informado"
        for key in ("cargo", "presentado"):
            if event.get(key):
                result[key] = event[key]
                result[key + "_sha256"] = evidence(folder, event[key])
        if result.get("cargo"):
            result["estado_cargo"] = "incorporado"
        if result.get("presentado") == BRIEF:
            raise ValueError("Conservar por separado la copia efectivamente presentada.")
    if kind == "resolucion":
        if event["resultado"] not in RESULTS:
            raise ValueError("Resultado de resolución desconocido.")
        result["sha256"] = evidence(folder, event["documento"])
        for point in event["planteos"]:
            if point.get("resultado") not in OUTCOMES or not all(
                point.get(key) for key in ("id", "pagina", "pasaje")
            ):
                raise ValueError("Relacionar cada planteo con su tratamiento, página y pasaje.")
        if event.get("notificacion"):
            if not event.get("constancia") or date.fromisoformat(event["notificacion"]) < when:
                raise ValueError("Verificar fecha y constancia de notificación.")
            result.update(
                notificacion=event["notificacion"],
                constancia=event["constancia"],
                acuse_sha256=evidence(folder, event["constancia"]),
            )
        if event.get("vencimiento"):
            if (
                not result.get("notificacion")
                or not event.get("computo")
                or date.fromisoformat(event["vencimiento"]) < date.fromisoformat(result["notificacion"])
            ):
                raise ValueError("Acreditar recepción y documentar el cómputo del recurso.")
            result.update(vencimiento=event["vencimiento"], computo=event["computo"])
    return result


def replace_fields(analysis, changes):
    """Mantener campos desconocidos y el cuerpo original al registrar un cambio de estado."""
    sections = analysis.split("---\n", 2)
    if len(sections) != 3 or sections[0]:
        raise ValueError("Completar el seguimiento del análisis antes de registrar actuaciones.")
    header = sections[1]
    for field, value in changes.items():
        pattern = re.compile(r"^" + re.escape(field) + r":.*$", re.MULTILINE)
        line = f"{field}: {value}"
        header = pattern.sub(lambda match: line, header) if pattern.search(header) else header + line + "\n"
    return "---\n" + header + "---\n" + sections[2]


def history(folder):
    analysis = inside(folder, ANALYSIS)
    if not analysis.is_file():
        return []
    return [
        json.loads(payload)
        for payload in re.findall(
            r"^```actuacion\n(.+)\n```$", analysis.read_text(encoding="utf-8"), re.MULTILINE
        )
    ]


def add_event(workspace, relative, event, expected):
    folder = inside(workspace.cases, relative)
    if len(relative.split("/")) != 3 or not folder.is_dir():
        raise ValueError("Seleccioná una carpeta de acta.")
    with exclusive(workspace.private / "escritura.lock"):
        if revision(folder) != expected:
            raise ValueError("El expediente cambió. Recargá antes de continuar.")
        analysis = inside(folder, ANALYSIS)
        if not read_front_matter(analysis):
            raise ValueError("Faltan datos de seguimiento.")
        entry = validate_event(folder, event)
        entries = history(folder)
        if entry in entries:
            return entry
        if entries and entries[-1]["fecha"] > entry["fecha"]:
            raise ValueError("La actuación es anterior a la última registrada. Revisar la cronología.")
        kind = entry["tipo"]
        changes = {"estado": EVENT_STATES[kind]}
        if kind in EVENT_DATES:
            changes[EVENT_DATES[kind]] = entry["fecha"]
        if kind == "resolucion":
            changes.update(
                fecha_notificacion_resolucion=entry.get("notificacion", ""),
                vencimiento_recurso=entry.get("vencimiento", ""),
            )
        elif kind in {"recurso", "cierre"}:
            changes.update(vencimiento_recurso="")
        updated = replace_fields(analysis.read_text(encoding="utf-8"), changes)
        block = json.dumps(entry, ensure_ascii=False, sort_keys=True)
        atomic_write(analysis, updated.rstrip() + "\n\n```actuacion\n" + block + "\n```\n")
        return entry
