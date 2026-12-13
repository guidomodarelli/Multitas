"""Generar dos entregas con una clave descartable y revisar cada una antes de abrirla."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".agents/distribucion"))
from verificar_zip import verify_zip
from proyecto import ENGINE_VERSION, catalog


def prepare(root):
    profile = root / "perfil-zip"
    profile.mkdir()
    (profile / "perfil-sintetico").touch()
    key = Ed25519PrivateKey.generate()
    modules = {name: item["version"] for name, item in catalog().items()}
    versions = {}
    with tempfile.TemporaryDirectory(dir=root) as temporary:
        secret = Path(temporary) / "ensayo"
        secret.write_bytes(key.private_bytes_raw())
        for folder, source in (("Primer proyecto", ROOT / "anterior"), ("Segunda copia", ROOT)):
            metadata = subprocess.check_output(
                [sys.executable, source / ".agents/distribucion/proyecto.py", root, secret], text=True, cwd=source,
            )
            expected, filename = metadata.strip().split()
            archive = root / filename
            info = verify_zip(archive, expected, key.public_key().public_bytes_raw(), ENGINE_VERSION, modules)
            print(f"{folder} {info['version']} verificado antes de extraer, {len(info['archivos'])} recursos.")
            with ZipFile(archive) as package:
                package.extractall(root / folder)
            versions[folder] = archive.stem
    if len(set(versions.values())) != 2:
        raise ValueError("El ensayo requiere dos versiones distintas.")
    with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as settings:
        print("ZIP_PROFILE=" + str(profile), file=settings)
        print("ZIP_PREVIOUS=" + versions["Primer proyecto"], file=settings)
        print("ZIP_PROJECT=" + versions["Segunda copia"], file=settings)


if __name__ == "__main__":
    prepare(Path(os.environ["RUNNER_TEMP"]))
