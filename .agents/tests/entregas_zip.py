"""Generar una entrega con una clave descartable, revisarla y extraerla en dos carpetas."""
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

# La primera carpeta registra el ensayo y la segunda comprueba que reabre los mismos datos.
FOLDERS = ("Primer proyecto", "Segunda copia")


def prepare(root):
    profile = root / "perfil-zip"
    profile.mkdir()
    (profile / "perfil-sintetico").touch()
    key = Ed25519PrivateKey.generate()
    modules = {name: item["version"] for name, item in catalog().items()}
    with tempfile.TemporaryDirectory(dir=root) as temporary:
        secret = Path(temporary) / "ensayo"
        secret.write_bytes(key.private_bytes_raw())
        metadata = subprocess.check_output(
            [sys.executable, ROOT / ".agents/distribucion/proyecto.py", root, secret], text=True, cwd=ROOT,
        )
    expected, filename = metadata.strip().split()
    archive = root / filename
    info = verify_zip(archive, expected, key.public_key().public_bytes_raw(), ENGINE_VERSION, modules)
    print(f"{info['version']} verificado antes de extraer, {len(info['archivos'])} recursos.")
    for folder in FOLDERS:
        with ZipFile(archive) as package:
            package.extractall(root / folder)
    with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as settings:
        print("ZIP_PROFILE=" + str(profile), file=settings)
        print("ZIP_PROJECT=" + archive.stem, file=settings)


if __name__ == "__main__":
    prepare(Path(os.environ["RUNNER_TEMP"]))
