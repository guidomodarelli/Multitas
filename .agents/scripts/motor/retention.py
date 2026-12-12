"""Cierre de jornada sobre una carpeta privada elegida por su titular."""

import hashlib
import json
import re
import secrets
import tempfile
from datetime import date, timedelta
from pathlib import Path

from .backups import decrypt, inventory, restore, save_copy, separate, stamp, verify_archive
from .constants import PROGRAM, RETENTION_JOURNAL as JOURNAL
from .locking import exclusive
from .storage import Workspace, digest, inside, read_json, write_json

DAILY = 7
WEEKLY = 4
FILENAME = re.compile(r"jornada-\d{4}-\d{2}-\d{2}-[0-9a-f]{16}\.copia")


def retention(entries):
    """Siete cierres distintos y el último de cuatro semanas completas anteriores."""
    latest = {}
    for item in entries:
        latest[date.fromisoformat(item["fecha"])] = item
    days = sorted(latest, reverse=True)
    daily = [latest[day] for day in days[:DAILY]]
    if not daily:
        return [], []
    first = days[len(daily) - 1]
    first_week = first - timedelta(days=first.weekday())
    weeks = {}
    for day in days[DAILY:]:
        if day < first_week:
            weeks.setdefault(day.isocalendar()[:2], latest[day])
    return daily, list(weeks.values())[:WEEKLY]


def restore_drill(source, password):
    """Ensayo aislado. Se comprueba el contenido sin cambiar la raíz del cliente."""
    with tempfile.TemporaryDirectory() as directory:
        target = Path(directory).resolve() / "ensayo"
        count = restore(source, target, password)
        if count != len(inventory(Workspace(target))):
            raise ValueError("La prueba mensual no pudo comprobar todos los documentos.")


def journal_for(space, destination):
    separate(space.root, destination)
    separate(PROGRAM, destination)
    if not destination.is_absolute() or not destination.is_dir() or destination.is_symlink():
        raise ValueError("Elegí una carpeta accesible en otra unidad privada.")
    folder = destination.resolve()
    path = inside(space.private, JOURNAL)
    state = read_json(path, {"copias": [], "destino": str(folder)})
    if state["destino"] != str(folder):
        raise ValueError("Reconectá la carpeta configurada para los cierres de jornada.")
    return path, state, folder


def checked_copy(folder, entry):
    name = entry["archivo"]
    if not FILENAME.fullmatch(name) or not name.startswith(f"jornada-{entry['fecha']}-"):
        raise ValueError("Nombre inesperado en el registro de copias. No se retiró el archivo.")
    path = inside(folder, name)
    if not path.is_file() or digest(path) != entry["huella"]:
        raise ValueError("Una copia registrada falta o fue modificada. Revisá la unidad sin eliminar archivos.")
    return path


def close_day(space, destination, password, today=None):
    """La rotación alcanza solo las copias propias identificadas y comprobadas por huella."""
    today = today or date.today()
    day = today.isoformat()
    with exclusive(space.private / "escritura.lock"):
        journal, state, folder = journal_for(space, destination)
        entries = state["copias"]
        if entries and day < entries[0]["fecha"]:
            raise ValueError("El cierre es anterior al último respaldo. Revisá la fecha del equipo.")
        records = inventory(space)
        fingerprint = hashlib.sha256(json.dumps(records, sort_keys=True).encode()).hexdigest()
        if not records and not entries:
            return {"cambio": False, "prueba": False, "diarias": 0, "semanales": 0, "archivos": 0}
        if entries:
            previous = checked_copy(folder, entries[0])
            # Una contraseña equivocada no puede sustituir una copia válida del mismo día.
            with tempfile.TemporaryFile() as checked:
                decrypt(previous, checked, password)
                verify_archive(checked)
        changed = not entries or entries[0]["contenido"] != fingerprint
        if changed:
            name = f"jornada-{day}-{secrets.token_hex(8)}.copia"
            target = inside(folder, name)
            if save_copy(space, target, password) != records:
                raise ValueError("Cambió el inventario. Se conservan las copias anteriores.")
            entries.append({"archivo": name, "huella": digest(target), "fecha": day, "contenido": fingerprint})
        daily, weekly = retention(entries)
        latest = checked_copy(folder, daily[0])
        drill = state.get("prueba", "")[:7] != day[:7]
        if drill:
            restore_drill(latest, password)
            state["prueba"] = day
        keep = daily + weekly
        obsolete = [checked_copy(folder, item) for item in entries if item not in keep]
        state["copias"] = keep
        write_json(journal, state)
        if changed:
            stamp(space, "ultima_copia")
        if drill:
            stamp(space, "ultima_prueba")
        for path in obsolete:
            path.unlink()
        return {
            "cambio": changed,
            "prueba": drill,
            "diarias": len(daily),
            "semanales": len(weekly),
            "archivos": len(records),
            "archivo": latest.name,
        }
