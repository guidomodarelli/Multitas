"""Control del distribuidor. Usar una copia confiable de esta herramienta antes de extraer el ZIP."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import stat
from zipfile import ZipFile

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

RECEIPT = ".agents/proyecto.json"
SIGNATURE = ".agents/firma.ed25519"
PUBLIC = ".agents/publica.ed25519"
METADATA = {RECEIPT, SIGNATURE, PUBLIC}
MAX_UNPACKED = 64 * 1024 * 1024


def verify_zip(path, expected_hash, public_key, engine, modules):
    """Exigir la huella y clave del canal de confianza, independientes del contenido recibido."""
    with path.open("rb") as stream:
        checksum = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(chunk)
        if checksum.hexdigest() != expected_hash:
            raise ValueError("La descarga no coincide con la huella externa. Conservá la versión anterior.")
        stream.seek(0)
        with ZipFile(stream) as package:
            entries = package.infolist()
            if not entries or sum(item.file_size for item in entries) > MAX_UNPACKED:
                raise ValueError("Tamaño de entrega no admitido.")
            prefix = entries[0].filename.split("/")[0] + "/"
            names = set()
            for member in entries:
                name = member.filename
                if (not name.startswith(prefix) or not stat.S_ISREG(member.external_attr >> 16)
                        or ":" in name or "\\" in name or name.casefold() in names
                        or any(not part or part.endswith((".", " ")) for part in name.split("/"))):
                    raise ValueError("Ruta ambigua o externa al proyecto.")
                names.add(name.casefold())
            raw = package.read(prefix + RECEIPT)
            Ed25519PublicKey.from_public_bytes(public_key).verify(package.read(prefix + SIGNATURE), raw)
            if package.read(prefix + PUBLIC) != base64.b64encode(public_key):
                raise ValueError("La clave incluida no es la del canal verificado.")
            info = json.loads(raw)
            if prefix != f"Multitas-{info['version']}/" or info["motor"] != engine or info["modulos"] != modules:
                raise ValueError("Versión, motor o módulos incompatibles.")
            if set(package.namelist()) != {prefix + name for name in METADATA.union(info["archivos"])}:
                raise ValueError("Hay archivos adicionales o faltantes.")
            for name, expected in info["archivos"].items():
                if hashlib.sha256(package.read(prefix + name)).hexdigest() != expected:
                    raise ValueError("El contenido de la descarga difiere del inventario firmado.")
            return info


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archivo", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("clave_publica")
    args = parser.parse_args()
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    from motor.constants import ENGINE_VERSION
    from motor.territories import catalog

    modules = {name: item["version"] for name, item in catalog().items()}
    result = verify_zip(args.archivo, args.sha256, base64.b64decode(args.clave_publica, validate=True), ENGINE_VERSION, modules)
    print(json.dumps({"version": result["version"], "archivos_verificados": len(result["archivos"])}))
