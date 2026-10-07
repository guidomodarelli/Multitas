"""Renderiza a PNG las páginas de un PDF que hay que revisar visualmente antes de entregarlo.

Uso:
  python previsualizar_pdf.py <archivo.pdf> [--salida DIR] [--buscar TEXTO]

Genera la primera página, la última y cada página que contenga TEXTO (por defecto, "PETITORIO").
Requiere el entorno del proyecto (.venv); ver .agents/rules/entorno.md.
"""
import argparse
import sys
import tempfile
from pathlib import Path

try:
    import pymupdf
except ImportError as import_error:
    raise SystemExit(
        f"previsualizar_pdf.py: falta la dependencia '{import_error.name}'. Preparar el entorno con "
        ".agents/scripts/setup.ps1 (Windows) o .agents/scripts/setup.sh (macOS/Linux) y ejecutar "
        "este script con el Python de .venv."
    ) from import_error

PREVIEW_DPI = 70
DEFAULT_SEARCH_TEXT = "PETITORIO"
TEMP_DIRECTORY_PREFIX = "previsualizacion_"


def main():
    parser = argparse.ArgumentParser(description="Renderiza las páginas clave de un PDF para revisarlas.")
    parser.add_argument("pdf", type=Path, help="PDF a revisar.")
    parser.add_argument("--salida", type=Path, help="Directorio de salida (por defecto, uno temporal nuevo).")
    parser.add_argument("--buscar", default=DEFAULT_SEARCH_TEXT, help='Texto cuyas páginas se renderizan (por defecto, "PETITORIO").')
    arguments = parser.parse_args()

    try:
        document = pymupdf.open(arguments.pdf)
    except Exception as open_error:
        raise SystemExit(f"previsualizar_pdf.py: no se pudo abrir '{arguments.pdf}': {open_error}") from open_error
    output_directory = arguments.salida or Path(tempfile.mkdtemp(prefix=TEMP_DIRECTORY_PREFIX))
    output_directory.mkdir(parents=True, exist_ok=True)

    search_text = arguments.buscar.casefold()
    page_indexes = {0, document.page_count - 1}
    page_indexes.update(index for index, page in enumerate(document) if search_text in page.get_text().casefold())
    for index in sorted(page_indexes):
        output_path = output_directory / f"pagina-{index + 1}.png"
        document[index].get_pixmap(dpi=PREVIEW_DPI).save(output_path)
        print(output_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
