"""Ciclo de vida de la lectura temporal de un acta, compartido por los dos agentes."""

import re
import secrets
import tempfile
from contextlib import contextmanager
from pathlib import Path

from .constants import PRIVATE_DIRECTORY_MODE
from .storage import digest, inside, read_json, write_json

MANIFEST = ".lectura.json"
TEMP_NAME = re.compile(r"acta_[0-9a-f]{32}")
OUTPUT_NAME = re.compile(
    r"(?:texto\.txt|metadatos\.json|(?:pagina-\d+|imagen-\d+-\d+)(?:-ampliada)*\.png)"
)


def fingerprint(folder):
    """Rechazar archivos añadidos, enlaces y subcarpetas antes de retirar una sola pieza."""
    files = {}
    for item in folder.iterdir():
        if item.name == MANIFEST:
            continue
        checked = inside(folder, item.name)
        if not OUTPUT_NAME.fullmatch(item.name) or not checked.is_file():
            raise ValueError("Hay archivos ajenos a la extracción. Revisá la carpeta antes de finalizar.")
        files[item.name] = digest(checked)
    return files


def verify(folder, *, finishing=False):
    """Para reanudar un cierre, admitir piezas ya retiradas pero nunca un archivo nuevo o editado."""
    root = Path(tempfile.gettempdir()).resolve()
    if not TEMP_NAME.fullmatch(folder.name) or folder.parent.resolve() != root or folder.is_symlink():
        raise ValueError("Solo se puede finalizar una lectura temporal creada por el extractor.")
    checked = inside(root, folder.name)
    marker = inside(checked, MANIFEST)
    if not marker.is_file():
        raise ValueError("Falta el inventario de esta lectura. Se conservan los archivos.")
    record = read_json(marker)
    files = fingerprint(checked)
    expected = record.get("archivos") if isinstance(record, dict) else None
    if (
        not isinstance(expected, dict)
        or record.get("lectura") != checked.name
        or not {"texto.txt", "metadatos.json"} <= expected.keys()
        or (not finishing and files != expected)
        or any(expected.get(name) != checksum for name, checksum in files.items())
    ):
        raise ValueError("La lectura cambió o contiene archivos ajenos. Se conserva la carpeta completa.")
    return checked, files


@contextmanager
def extraction_directory(chosen=None):
    """Publicar la lectura completa y descartar el trabajo parcial incluso al interrumpirlo."""
    if chosen is not None:
        chosen.mkdir(parents=True, exist_ok=True)
        if (chosen / MANIFEST).exists():
            raise ValueError("Elegí una salida que no contenga otra lectura temporal.")
        yield chosen, chosen
        return
    with tempfile.TemporaryDirectory(prefix="lectura-") as temporary:
        staging = Path(temporary).resolve() / "contenido"
        staging.mkdir(mode=PRIVATE_DIRECTORY_MODE)
        target = staging.parent.parent / ("acta_" + secrets.token_hex(16))
        yield staging, target
        write_json(staging / MANIFEST, {"lectura": target.name, "archivos": fingerprint(staging)})
        staging.rename(target)


@contextmanager
def enlargement_path(image, chosen=None):
    """Una ampliación automática pertenece a la lectura. Las salidas elegidas quedan aparte."""
    target = chosen or image.with_name(image.stem + "-ampliada.png")
    if not (target.parent / MANIFEST).is_file():
        yield target, target
        return
    if chosen is not None:
        raise ValueError("Guardá la ampliación elegida fuera de la carpeta temporal.")
    folder, files = verify(image.parent)
    if image.name not in files or not OUTPUT_NAME.fullmatch(target.name):
        raise ValueError("La imagen no pertenece a esta lectura temporal.")
    with tempfile.TemporaryDirectory(dir=folder) as temporary:
        staged = Path(temporary) / target.name
        yield staged, target
        files[target.name] = digest(staged)
        staged.replace(inside(folder, target.name))
    write_json(folder / MANIFEST, {"lectura": folder.name, "archivos": files})


def finish_extraction(folder):
    """Retirar las copias verificadas. Nunca recorrer ni borrar directorios ajenos."""
    directory, files = verify(folder, finishing=True)
    for name, checksum in files.items():
        item = inside(directory, name)
        if digest(item) != checksum:
            raise ValueError("Una copia cambió durante el cierre. Se detuvo la limpieza.")
        item.unlink()
    inside(directory, MANIFEST).unlink()
    directory.rmdir()
