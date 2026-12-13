"""Armar fuera del repositorio el ZIP de trabajo para Claude Code y Codex."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
from motor.constants import PROGRAM, ENGINE_VERSION
from motor.storage import PROJECT_RECEIPT, digest, inside
from motor.territories import catalog

VERSION = "2.1.0"
INVENTORY = HERE / "proyecto.json"
# Los PDF de las guías para el cliente se versionan ya generados; su texto de origen es el .md vecino.
BINARY_GUIDE_SUFFIX = ".pdf"
FORBIDDEN = re.compile(r"(?i)BEGIN .*PRIVATE KEY|gh[pousr]_[a-z0-9]{25,}|sk-[a-z0-9_]{30,}|/home/[^/]+/|github\.com/guidomodarelli")


def resources(program):
    """El inventario fija orígenes y destinos. No recorrer la carpeta de trabajo ni seguir enlaces.

    Los PDF de las guías se entregan tal cual (binarios, sin normalizar saltos de línea). Su control de
    información privada se hace sobre el .md de origen, que debe existir al lado con el mismo nombre.
    """
    selected = json.loads(INVENTORY.read_text(encoding="utf-8"))
    for name, entry in selected.items():
        source = inside(program, entry["origen"])
        if source.suffix == BINARY_GUIDE_SUFFIX:
            content = source.read_bytes()
            text = inside(program, entry["origen"][:-len(BINARY_GUIDE_SUFFIX)] + ".md").read_text(encoding="utf-8")
        else:
            content = source.read_bytes().replace(b"\r\n", b"\n")
            text = content.decode("utf-8")
        if hashlib.sha256(content).hexdigest() != entry["sha256"]:
            raise ValueError(f"Revisar la huella de {entry['origen']} antes de preparar el ZIP.")
        if FORBIDDEN.search(text):
            raise ValueError(f"Posible información privada en {name}.")
        # cmd.exe espera CRLF. El inventario firmado debe cubrir los bytes entregados.
        yield name, content.replace(b"\n", b"\r\n") if name.endswith(".cmd") else content


def build_project(destination, key, program=PROGRAM):
    destination = destination.resolve()
    if destination.is_relative_to(program.resolve()):
        raise ValueError("La entrega debe quedar fuera del repositorio.")
    files = dict(resources(program))
    name = f"Multitas-{VERSION}"
    receipt = {
        "version": VERSION, "motor": ENGINE_VERSION,
        "modulos": {name: item["version"] for name, item in catalog(program / ".agents").items()},
        "sistemas": ["windows-x64", "macos-arm64", "macos-x64", "linux-x64"],
        "python": "3.13.18",
        "archivos": {path: hashlib.sha256(data).hexdigest() for path, data in files.items()},
    }
    raw = json.dumps(receipt, sort_keys=True, ensure_ascii=False).encode()
    files[PROJECT_RECEIPT] = raw
    files[".agents/firma.ed25519"] = key.sign(raw)
    files[".agents/publica.ed25519"] = base64.b64encode(key.public_key().public_bytes_raw())
    destination.mkdir(mode=0o700, parents=True, exist_ok=True)
    output = destination / (name + ".zip")
    with ZipFile(output, "x") as archive:
        for path, content in sorted(files.items()):
            member = ZipInfo(f"{name}/{path}")
            member.create_system = 3
            member.external_attr = 0o100600 << 16
            archive.writestr(member, content, compress_type=ZIP_DEFLATED)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destino", type=Path)
    parser.add_argument("clave", type=Path)
    args = parser.parse_args()
    if args.clave.resolve().is_relative_to(PROGRAM):
        parser.error("La clave debe permanecer fuera del proyecto.")
    key = Ed25519PrivateKey.from_private_bytes(args.clave.read_bytes())
    output = build_project(args.destino, key)
    print(digest(output), output.name)


if __name__ == "__main__":
    main()
