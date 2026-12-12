"""Separación de programa, instalación y datos. Una raíz configurada nunca se crea al leer."""

import hashlib
import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

from .constants import CASES, INBOX, PRIVATE, PROGRAM


def inside(root, relative):
    """Rechaza rutas absolutas, tramos ambiguos, enlaces y dispositivos Windows."""
    name = str(relative)
    windows = PureWindowsPath(name)
    if not name or "\\" in name or windows.drive or windows.root or "\0" in name:
        raise ValueError("Ruta externa o inválida.")
    target = root.resolve()
    for part in name.split("/"):
        if part in ("", ".", "..") or ":" in part or part.endswith((" ", ".")):
            raise ValueError("Componente de ruta inválido.")
        if part.upper().split(".")[0] in WINDOWS_RESERVED:
            raise ValueError("Nombre reservado en Windows.")
        target /= part
        if target.is_symlink() or target.resolve() != target:
            raise ValueError("La ruta contiene un enlace. Elegí un archivo directo.")
    return target


WINDOWS_RESERVED = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"{prefix}{index}" for prefix in ("COM", "LPT") for index in range(1, 10)),
}


def digest(path):
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def atomic_write(path, content):
    """Publica un archivo completo en el mismo volumen, incluso en Windows."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as pending:
        temporary = Path(pending.name)
        try:
            pending.write(content if isinstance(content, bytes) else content.encode("utf-8"))
            pending.flush()
            os.fsync(pending.fileno())
            pending.close()
            os.replace(temporary, path)
        finally:
            pending.close()
            temporary.unlink(missing_ok=True)


def write_json(path, payload):
    atomic_write(path, json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


def read_json(path, default=None):
    if not path.exists() and default is not None:
        return default
    return json.loads(path.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class Workspace:
    root: Path

    @property
    def cases(self):
        return inside(self.root, CASES)

    @property
    def inbox(self):
        return inside(self.root, INBOX)

    @property
    def private(self):
        return inside(self.root, PRIVATE)

    def folders(self):
        for folder in sorted(self.cases.glob("*/*/*")):
            if folder.is_dir():
                yield inside(self.cases, folder.relative_to(self.cases).as_posix())


def configuration(program=PROGRAM):
    if (program / "instalacion.json").is_file():
        return program.parent.parent / "configuracion.json"
    return program / PRIVATE / "configuracion.json"


def workspace(program=PROGRAM):
    config = configuration(program)
    if not config.exists() and not (program / "instalacion.json").exists():
        return Workspace(program)
    settings = read_json(config, {})
    root = Path(settings.get("datos", ""))
    if not root.is_absolute() or root.resolve().is_relative_to(program.resolve()):
        raise ValueError("Configurá una ubicación privada absoluta fuera del programa.")
    selected = Workspace(root.resolve())
    if not selected.cases.is_dir() or not os.access(selected.cases, os.R_OK | os.X_OK):
        raise ValueError("Datos inaccesibles. Reconectá la ubicación privada o restaurá el respaldo.")
    return selected


def read_front_matter(analysis_path):
    """Lee solo el bloque inicial cerrado. No interpreta el cuerpo como configuración."""
    lines = analysis_path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    fields = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return fields
        if ":" in line and not line.lstrip().startswith("#"):
            key, value = line.split(":", 1)
            fields[key.strip()] = value.split(" #", 1)[0].strip() or None
    return {}
