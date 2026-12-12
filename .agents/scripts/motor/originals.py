"""Custodia de originales en ingresos individuales y por lote."""

import shutil
import tempfile
from pathlib import Path

from .constants import CASES, ORIGINAL_EXTENSIONS
from .paths import MAX_RELATIVE_PATH_LENGTH, case_path_problems
from .storage import digest, inside


def destination(workspace, case, filename, checksum):
    if Path(filename).name != filename or Path(filename).suffix.lower() not in ORIGINAL_EXTENSIONS:
        raise ValueError("Formato de original no admitido.")
    parts = case.split("/")
    if len(parts) != 3 or "por-identificar" in parts or "sin-titular" in parts:
        raise ValueError("Falta confirmar juzgado, titular o acta.")
    if any(
        folder.name == parts[2] and folder != inside(workspace.cases, case) for folder in workspace.folders()
    ):
        raise ValueError("El acta ya figura en otra carpeta. Resolver la discrepancia.")
    relative = f"{CASES}/{case}/{filename}"
    if case_path_problems(relative, workspace.root):
        raise ValueError("La carpeta del expediente o el nombre del archivo no es válido.")
    if len(relative) > MAX_RELATIVE_PATH_LENGTH:
        relative = f"{CASES}/{case}/entrada-{checksum[:8]}{Path(filename).suffix.lower()}"
    if len(relative) > MAX_RELATIVE_PATH_LENGTH:
        raise ValueError("Acortar la ruta de la carpeta antes de archivar.")
    return inside(workspace.root, relative)


def copy_verified(original, target, checksum):
    """Publicar sin pisar un archivo ajeno y mantener la entrada hasta completar la operación."""
    if original.is_symlink() or not original.is_file() or digest(original) != checksum:
        raise ValueError("Cambió el original. Volver a inventariar.")
    if target.exists() and digest(target) != checksum:
        raise ValueError("Ya existe un archivo diferente. Conservar ambos y resolver el nombre.")
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        with tempfile.TemporaryDirectory(dir=target.parent) as directory:
            staging = Path(directory) / "copia"
            shutil.copyfile(original, staging)
            if digest(staging) != checksum:
                raise ValueError("Falló la verificación de copia. Se conservó la entrada.")
            target.hardlink_to(staging)
    if digest(target) != checksum:
        raise ValueError("La copia no coincide con el original.")


def finish_transfer(original, target, checksum):
    """Retirar solo la entrada verificada después de publicar la copia y, si corresponde, el índice."""
    if target.is_symlink() or not target.is_file() or digest(target) != checksum:
        raise ValueError("La copia cambió antes de terminar el traslado. Se conserva la entrada.")
    if original.is_symlink() or not original.is_file() or digest(original) != checksum:
        raise ValueError("La entrada cambió durante el traslado. Revisá las dos versiones.")
    try:
        original.unlink()
    except OSError as error:
        raise ValueError(
            "La copia quedó verificada, pero la entrada sigue en su lugar. Revisá los permisos y reintentá."
        ) from error
