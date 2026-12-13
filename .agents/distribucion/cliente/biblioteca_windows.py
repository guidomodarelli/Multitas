"""Hacer visible la biblioteca de C++ solo para PyMuPDF en el entorno privado de Windows."""
import hashlib
import os
from pathlib import Path
import sys
import tempfile

# msvc-runtime 14.51.36231 para CPython 3.13 x64, fijado en requisitos.txt.
LIBRARY = "msvcp140.dll"
SHA256 = "7c26614e1d733892c2deac7e245ce115504b1d80592dd0a01b08e3e5a55f89ca"


def verify(path):
    if not path.is_file() or path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != SHA256:
        raise ValueError("La biblioteca de lectura de PDF no coincide con la versión verificada.")


def prepare(environment):
    """Publicar una copia verificada junto a la extensión nativa sin reemplazar archivos existentes."""
    environment = environment.absolute()
    source = environment / LIBRARY
    folder = environment / "Lib/site-packages/pymupdf"
    if not folder.is_dir() or folder.resolve() != folder or source.resolve() != source:
        raise ValueError("Se requiere una carpeta de PyMuPDF local y sin enlaces.")
    verify(source)
    destination = folder / LIBRARY
    if not destination.exists():
        with tempfile.TemporaryDirectory(dir=folder) as temporary:
            staged = Path(temporary) / LIBRARY
            staged.write_bytes(source.read_bytes())
            verify(staged)
            destination.hardlink_to(staged)
    verify(destination)


if __name__ == "__main__":
    project = Path(__file__).resolve().parents[2]
    environment = project / ".venv"
    if os.name != "nt" or Path(sys.prefix).resolve() != environment:
        sys.exit("Se requiere el entorno privado de Windows de este proyecto.")
    try:
        prepare(environment)
    except (OSError, ValueError) as error:
        sys.exit(f"No se pudo preparar la lectura de PDF en Windows. {error}")
