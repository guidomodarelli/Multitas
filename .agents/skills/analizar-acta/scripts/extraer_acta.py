"""Extrae de un acta de infracción en PDF todo lo necesario para analizarla.

Subcomandos:
  extraer <acta.pdf> [--salida DIR]
      Guarda en DIR (por defecto, un directorio temporal nuevo):
        - texto.txt: texto de todas las páginas, respetando la disposición;
        - metadatos.json: cantidad de páginas y metadatos del PDF (generador, fecha de creación, etc.);
        - pagina-<N>.png: cada página renderizada;
        - imagen-<pagina>-<indice>.png: cada imagen incrustada (fotos de la infracción, patente, firmas).
  finalizar <directorio-temporal>
      Retira la lectura temporal tras cotejar su inventario. No admite carpetas elegidas con --salida.
  ampliar <imagen.png> <x0> <y0> <x1> <y1> [--escala N] [--salida archivo.png]
      Recorta y amplía una región de una imagen. Sirve para leer contadores de semáforo,
      patentes, campos del formulario o leyendas sobreimpresas.

Requiere el entorno del proyecto (.venv); ver .agents/rules/entorno.md.
"""
import argparse
import json
import signal
import sys
from pathlib import Path

try:
    import pymupdf
except ImportError as import_error:
    raise SystemExit(
        f"extraer_acta.py: falta la dependencia '{import_error.name}'. Preparar el entorno con "
        ".agents/scripts/setup.ps1 (Windows) o .agents/scripts/setup.sh (macOS/Linux) y ejecutar "
        "este script con el Python de .venv."
    ) from import_error

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
from motor.documents import read_page
from motor.extractions import enlargement_path, extraction_directory, finish_extraction

PAGE_RENDER_DPI = 150
DEFAULT_ZOOM_SCALE = 2.0
# Los Pixmap con más de 4 componentes (CMYK con alfa, etc.) no se pueden guardar como PNG sin convertir.
MAX_PNG_COMPONENTS = 4


def extract_acta(pdf_path, output_directory=None):
    """Guarda texto, metadatos, páginas renderizadas e imágenes incrustadas del acta."""
    try:
        document = pymupdf.open(pdf_path)
    except Exception as open_error:
        raise SystemExit(f"extraer_acta.py: no se pudo abrir el PDF '{pdf_path}': {open_error}") from open_error

    with document, extraction_directory(output_directory) as (working, final):
        metadata, image_count = render_pages(document, pdf_path, working)
    print(f"Extracción en: {final}")
    print(f"{metadata['paginas']} páginas, {image_count} imágenes incrustadas.")
    print(f"Generador: {metadata.get('creator') or '-'} | Creación: {metadata.get('creationDate') or '-'}")
    if output_directory is None:
        print("Al terminar la lectura, ejecutar el subcomando finalizar con la ruta de la extracción.")
    return final


def render_pages(document, pdf_path, output_directory):
    """Guardar la lectura y las imágenes antes de publicar el directorio temporal."""
    page_texts = []
    image_count = 0
    for page_number, page in enumerate(document, start=1):
        text, method, rotation, notice = read_page(page)
        page_texts.append(f"===== Página {page_number} =====\n{text}")
        if notice:
            print(f"Página {page_number} ({method}, giro {rotation}°). {notice}")
        page.get_pixmap(dpi=PAGE_RENDER_DPI).save(output_directory / f"pagina-{page_number}.png")
        for image_index, image_info in enumerate(page.get_images(full=True), start=1):
            pixmap = pymupdf.Pixmap(document, image_info[0])
            if pixmap.n > MAX_PNG_COMPONENTS:
                pixmap = pymupdf.Pixmap(pymupdf.csRGB, pixmap)
            pixmap.save(output_directory / f"imagen-{page_number}-{image_index}.png")
            image_count += 1

    (output_directory / "texto.txt").write_text("\n\n".join(page_texts), encoding="utf-8")
    metadata = {"archivo": str(pdf_path), "paginas": document.page_count, **document.metadata}
    (output_directory / "metadatos.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    return metadata, image_count


def zoom_region(image_path, region, scale, output_path=None):
    """Recorta la región (x0, y0, x1, y1), en píxeles de la imagen original, y la amplía."""
    try:
        image_document = pymupdf.open(image_path)
    except Exception as open_error:
        raise SystemExit(f"extraer_acta.py: no se pudo abrir la imagen '{image_path}': {open_error}") from open_error
    with image_document, enlargement_path(image_path, output_path) as (working, target):
        render_zoom(image_document, image_path, region, scale, working)
    print(f"Ampliación guardada en: {target}")


def render_zoom(image_document, image_path, region, scale, working):
    page = image_document[0]
    # Al abrir una imagen como documento, la página se mide en puntos y no en píxeles:
    # se convierte la región para que el usuario trabaje siempre en píxeles de la imagen original.
    image_width_pixels = pymupdf.Pixmap(str(image_path)).width
    points_per_pixel = page.rect.width / image_width_pixels
    pixel_bounds = pymupdf.Rect(0, 0, image_width_pixels, page.rect.height / points_per_pixel)
    pixel_region = pymupdf.Rect(*region)
    if pixel_region.is_empty or not pixel_bounds.contains(pixel_region):
        raise SystemExit(
            f"extraer_acta.py: la región {region} no está dentro de la imagen '{image_path}' "
            f"(tamaño {int(pixel_bounds.width)}x{int(pixel_bounds.height)} píxeles)."
        )
    clip = pixel_region * points_per_pixel
    zoom = scale / points_per_pixel
    page.get_pixmap(clip=clip, matrix=pymupdf.Matrix(zoom, zoom)).save(working)


def build_parser():
    parser = argparse.ArgumentParser(description="Extrae y amplía el contenido de un acta de infracción en PDF.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    extract_parser = subparsers.add_parser("extraer", help="Extrae texto, metadatos, páginas e imágenes del acta.")
    extract_parser.add_argument("pdf", type=Path, help="Ruta del PDF del acta.")
    extract_parser.add_argument("--salida", type=Path, help="Directorio de salida (por defecto, uno temporal nuevo).")

    zoom_parser = subparsers.add_parser("ampliar", help="Recorta y amplía una región de una imagen extraída.")
    zoom_parser.add_argument("imagen", type=Path, help="Ruta de la imagen (por ejemplo, imagen-1-2.png).")
    zoom_parser.add_argument("region", type=float, nargs=4, metavar=("X0", "Y0", "X1", "Y1"), help="Región en píxeles de la imagen original.")
    zoom_parser.add_argument("--escala", type=float, default=DEFAULT_ZOOM_SCALE, help="Factor de ampliación (por defecto, 2).")
    zoom_parser.add_argument("--salida", type=Path, help="Archivo PNG de salida (por defecto, <imagen>-ampliada.png).")
    finish_parser = subparsers.add_parser("finalizar", help="Retira solo los archivos de la lectura temporal.")
    finish_parser.add_argument("directorio", type=Path)
    return parser


def main():
    arguments = build_parser().parse_args()
    try:
        if arguments.command == "extraer":
            extract_acta(arguments.pdf, arguments.salida)
        elif arguments.command == "finalizar":
            finish_extraction(arguments.directorio)
            print("Lectura temporal retirada.")
        else:
            zoom_region(arguments.imagen, arguments.region, arguments.escala, arguments.salida)
    except (OSError, ValueError) as error:
        reason = error.strerror if isinstance(error, OSError) else str(error)
        raise SystemExit(f"extraer_acta.py: no se completó {arguments.command}. {reason}") from error
    except KeyboardInterrupt:
        print("Lectura interrumpida. Si la carpeta ya se publicó, usá finalizar con su ruta.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    # Convertir la cancelación ordinaria del proceso en una salida que libere el directorio parcial.
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    sys.exit(main())
