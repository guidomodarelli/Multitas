"""Diagnóstico local para los agentes. No imprime rutas ni modifica expedientes."""
import base64
import json
import os
from pathlib import Path
import sys
import tempfile

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from motor.constants import ENGINE_VERSION, PROGRAM, PRIVATE_DIRECTORY_MODE
from motor.locking import BusyError, exclusive
from motor.storage import (
    PROJECT_RECEIPT, Workspace, configuration, digest, inside,
    protect_private_directory, workspace, write_json,
)
from motor.territories import catalog


WAIT_SECONDS = 10


class DeliveryError(ValueError):
    """Mensaje de validación que no revela rutas ni datos del equipo."""


def previous_copy():
    """Detectar solo la instalación 1.x estándar del usuario, sin recorrer sus documentos."""
    if sys.platform == "win32":
        base = Path(os.environ["LOCALAPPDATA"])
    elif sys.platform == "darwin":
        base = Path.home() / "Library/Application Support"
    else:
        base = Path.home() / ".local/share"
    return (base / "Margen/configuracion.json").is_file()


def verify_project():
    """Verificar el inventario de esta entrega antes de asociarla al espacio de datos."""
    receipt = inside(PROGRAM, PROJECT_RECEIPT)
    raw = receipt.read_bytes()
    public = inside(PROGRAM, ".agents/publica.ed25519").read_text(encoding="ascii")
    key = Ed25519PublicKey.from_public_bytes(base64.b64decode(public, validate=True))
    signature = inside(PROGRAM, ".agents/firma.ed25519").read_bytes()
    key.verify(signature, raw)
    info = json.loads(raw)
    for name, expected in info["archivos"].items():
        if digest(inside(PROGRAM, name)) != expected:
            raise DeliveryError("La copia del proyecto cambió. Conservá las ediciones y usá una carpeta nueva.")
    modules = {name: module["version"] for name, module in catalog().items()}
    if info["motor"] != ENGINE_VERSION or info["modulos"] != modules:
        raise DeliveryError("La versión del proyecto y sus módulos no son compatibles.")
    return info


def test_document():
    """Ejercitar el lector y las dependencias de exportación con un PDF en un espacio descartable."""
    import pymupdf
    import markdown
    from docx import Document
    from PIL import Image
    from motor.batches import inventory

    with tempfile.TemporaryDirectory() as directory:
        space = Workspace(Path(directory))
        space.inbox.mkdir()
        sample = space.inbox / "prueba.pdf"
        with pymupdf.open() as document:
            document.new_page().insert_text((50, 80), "ENSAYO - ACTA DE INFRACCION 00-000-00000001-0")
            document.save(sample)
        result = inventory(space, "prueba", [sample], allow_ocr=False)
        if result["actas"] != 1 or len(result["documentos"][0]["paginas"]) != 1:
            raise DeliveryError("El lector no reconoció el acta de prueba.")
        word = Document()
        word.add_paragraph(markdown.markdown("Prueba"))
        word.save(space.root / "prueba.docx")
        Image.new("RGB", (2, 2)).save(space.root / "prueba.png")


def prepare_data():
    """Compartir ubicación entre versiones, sin reinicializar una raíz desconectada."""
    config = configuration()
    parent = config.parent
    parent.mkdir(mode=PRIVATE_DIRECTORY_MODE, exist_ok=True)
    protect_private_directory(parent, managed=False)
    with exclusive(inside(parent, "preparacion.lock"), wait_seconds=WAIT_SECONDS):
        if not config.exists():
            data = inside(parent, "datos")
            if data.exists() and any(data.iterdir()):
                raise DeliveryError("Hay datos sin configuración. Conservarlos y comprobar su origen.")
            data.mkdir(mode=PRIVATE_DIRECTORY_MODE, exist_ok=True)
            protect_private_directory(data, managed=False)
            inside(data, "juzgados").mkdir(exist_ok=True)
            write_json(config, {"datos": str(data)})
        space = workspace()
        with exclusive(inside(space.private, "escritura.lock"), wait_seconds=WAIT_SECONDS):
            with tempfile.TemporaryFile(dir=space.private) as control:
                control.write(b"ok")
                control.flush()


def main():
    try:
        info = verify_project()
        test_document()
        prepare_data()
    except (BusyError, DeliveryError) as error:
        print(str(error), file=sys.stderr)
        return 1
    except InvalidSignature:
        print("El inventario no supera la verificación de firma.", file=sys.stderr)
        return 1
    except (OSError, ValueError, RuntimeError, ImportError, KeyError) as error:
        print(f"No se completó la preparación del proyecto ({type(error).__name__}). "
              "Verificá la copia, las dependencias y el acceso a los datos.", file=sys.stderr)
        return 1
    print(json.dumps({
        "version": info["version"], "motor": info["motor"], "modulos": info["modulos"],
        "sistemas": info["sistemas"], "python": info["python"], "instalacion_anterior": previous_copy(),
        "ultima_consulta": None, "actualizaciones": "sin consulta remota, entrega manual",
        "actas": 1, "paginas": 1,
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
