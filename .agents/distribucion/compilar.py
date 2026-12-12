"""Solo para regresiones de versiones 1.x. Las entregas actuales se crean con proyecto.py."""

import base64
import hashlib
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile, ZIP_DEFLATED


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
from motor.constants import PROGRAM, SCHEMA, ENGINE_VERSION
from motor.release import DESCRIPTOR, MANIFEST, SIGNATURE, VERSION, RUNTIME_PATH
from motor.storage import inside, digest, read_json
from motor.territories import catalog

TRUSTED = read_json(HERE / "dependencias.json")
SOURCES = read_json(HERE / "archivos.json")
PROHIBITED = re.compile(
    r"(?i)(?:BEGIN .*PRIVATE KEY|gh[pousr]_[a-z0-9]{25,}|sk-[a-z0-9]{30,}|/home/[^/]+/|github\.com/guidomodarelli|(?:\d{2,3}-\d{3}-\d{6,}-\d)(?<!00-000-00000001-0))"
)


def approved_files(root=PROGRAM):
    """Rechazar incluso un cambio en una plantilla aprobada hasta su revisión para distribución."""
    for name, checksum in SOURCES.items():
        source = inside(root, name)
        content = source.read_bytes().replace(b"\r\n", b"\n") if source.is_file() else b""
        if hashlib.sha256(content).hexdigest() != checksum:
            raise ValueError(f"Revisar autorización y huella de {name}.")
        if PROHIBITED.search(content.decode("utf-8")):
            raise ValueError(f"Revisar posibles datos privados en {name}.")
        destination = {
            ".agents/distribucion/instrucciones.md": "AGENTS.md",
            ".agents/distribucion/entorno-cliente.md": ".agents/rules/entorno.md",
        }.get(name, name)
        yield destination, content


def wheel_files(path, checksum, packages, selection=None):
    """Copiar solo las entradas autorizadas de los wheels con datos fuera de site-packages."""
    if digest(path) != checksum:
        raise ValueError(f"Dependencia alterada. Revisar {path.name}.")
    with ZipFile(path) as distribution:
        if selection is not None:
            for member, destination in selection.items():
                yield "runtime/" + destination, distribution.read(member)
            return
        for name in distribution.namelist():
            if not name.endswith("/"):
                yield packages + name, distribution.read(name)


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def build(package, version, platform, private_key, runtime, program=PROGRAM):
    if not VERSION.fullmatch(version) or platform not in RUNTIME_PATH:
        raise ValueError("Seleccioná versión y plataforma compatibles.")
    key = base64.b64encode(private_key.public_key().public_bytes_raw()).decode("ascii")
    files = {}
    info = {
        "esquema": SCHEMA,
        "motor": ENGINE_VERSION,
        "plataforma": platform,
        "version": version,
        "modulos": {key: item["version"] for key, item in catalog(program / ".agents").items()},
        "archivos": files,
    }
    with ZipFile(package, "x", compression=ZIP_DEFLATED, compresslevel=6) as archive:

        def add(name, content):
            if name in files or name in (MANIFEST, SIGNATURE) or "\\" in name or ".." in name.split("/"):
                raise ValueError("Entrada de distribución ambigua.")
            files[name] = hashlib.sha256(content).hexdigest()
            archive.writestr(name, content)

        for name, content in approved_files(program):
            add(name, content)
        for name, content in runtime:
            if not name.startswith("runtime/"):
                raise ValueError("Componente fuera del intérprete.")
            add(name, content)
        add("CLAUDE.md", b"@AGENTS.md\n")
        add(DESCRIPTOR, canonical({"clave_publica": key, "version": version, "canal": "ensayo"}))
        body = canonical(info)
        archive.writestr(MANIFEST, body)
        archive.writestr(SIGNATURE, private_key.sign(body))
    return info
