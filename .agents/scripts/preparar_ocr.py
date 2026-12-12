"""Instala solo el modelo español opcional dentro del entorno del proyecto."""
import hashlib
import shutil
import urllib.request
from pathlib import Path

from motor.storage import atomic_write

MODEL_URL = "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/spa.traineddata"
EXPECTED = "6f2e04d02774a18f01bed44b1111f2cd7f3ba7ac9dc4373cd3f898a40ea6b464"
MODEL = Path(__file__).resolve().parents[2] / ".venv/tessdata/spa.traineddata"


def prepare():
    if not shutil.which("tesseract"):
        raise SystemExit("Instalá Tesseract o continuá con lectura visual. El PDF de texto sigue disponible.")
    if MODEL.exists() and hashlib.sha256(MODEL.read_bytes()).hexdigest() == EXPECTED:
        return
    try:
        with urllib.request.urlopen(MODEL_URL, timeout=25) as stream:
            content = stream.read(8 * 1024 * 1024)
    except OSError as error:
        raise SystemExit("No se pudo descargar el modelo en español. Revisá la conexión.") from error
    if hashlib.sha256(content).hexdigest() != EXPECTED:
        raise SystemExit("El modelo español cambió. Verificá su procedencia antes de actualizar la huella.")
    atomic_write(MODEL, content)


if __name__ == "__main__":
    prepare()
