"""Descarga una norma desde su fuente oficial y muestra el texto literal de un artículo.

Uso:
  python extraer_articulo.py <url-oficial> <articulo> [--max-caracteres N]

Ejemplos:
  python extraer_articulo.py https://servicios.infoleg.gob.ar/infolegInternet/anexos/0-4999/818/texact.htm 44
  python extraer_articulo.py https://normas.gba.gob.ar/documentos/62v1DFL6.html "28 bis"

Muestra todas las apariciones del artículo, porque una misma norma puede repetir la numeración
(por ejemplo, el Decreto 532/09 tiene un art. 22 en su texto y otro en el Anexo V). Hay que elegir
la que corresponde según el contexto que se imprime antes de cada aparición.

Solo usa la biblioteca estándar de Python: no necesita el entorno .venv.
"""
import argparse
import html
import re
import sys
import urllib.error
import urllib.request
from datetime import date

REQUEST_TIMEOUT_SECONDS = 60
USER_AGENT = "Mozilla/5.0 (verificacion-normativa)"
DEFAULT_MAX_CHARACTERS = 4000
CONTEXT_BEFORE_CHARACTERS = 150
FALLBACK_ENCODING = "cp1252"
# Encabezado de artículo: "ARTICULO 44", "ARTÍCULO 7º", "Artículo 38°:", "Art. 70.-".
ARTICLE_HEADING_PATTERN = r"(?:ART[IÍ]CULO|Art[ií]culo|Art\.)\s*"
ARTICLE_SUFFIXES = r"(?:bis|ter|quater|quinquies|sexies)"
# Un encabezado cierra el número (y su sufijo) con ".", "-", ":", "—" o "(". Así se descartan las
# referencias cruzadas como "artículo 22 de la Ley Nacional", que no inician un artículo.
HEADING_END_PATTERN = r"\s*[°º]?\s*(?=[.\-:—–(])"
NEXT_ARTICLE_PATTERN = re.compile(
    ARTICLE_HEADING_PATTERN + r"\d+(?:\s+" + ARTICLE_SUFFIXES + r")?" + HEADING_END_PATTERN, re.IGNORECASE
)


def fetch_page(url):
    """Descarga la página y la convierte en texto plano con espacios normalizados."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            raw_content = response.read()
            declared_charset = response.headers.get_content_charset()
    except urllib.error.URLError as download_error:
        raise SystemExit(f"extraer_articulo.py: no se pudo descargar {url}: {download_error}") from download_error

    for encoding in filter(None, (declared_charset, "utf-8")):
        try:
            page = raw_content.decode(encoding)
            break
        except (UnicodeDecodeError, LookupError):
            continue
    else:
        # InfoLEG publica en Windows-1252 sin declararlo siempre en la cabecera HTTP.
        page = raw_content.decode(FALLBACK_ENCODING, errors="replace")

    return page


def plain_text(page):
    page = re.sub(r"(?is)<(script|style|xml)\b.*?</\1>", " ", page)
    page = re.sub(r"<[^>]+>", " ", page)
    return re.sub(r"\s+", " ", html.unescape(page)).strip()


def fetch_text(url):
    return plain_text(fetch_page(url))


def is_reference(text, offset):
    """Una remisión al final de una oración también termina en punto."""
    return bool(re.search(r"\b(?:del|en el|según el|véase el|al|por el|ver el)\s+$",
                          text[max(0, offset - 35):offset], re.IGNORECASE))


def find_article(text, article):
    """Devuelve (contexto previo, texto del artículo) para cada aparición del artículo pedido."""
    number_and_suffix = r"\s+".join(map(re.escape, article.split()))
    # Excluye "28" cuando el texto dice "28 bis" o "28 ter", salvo que se haya pedido ese sufijo.
    excluded_suffix = "" if len(article.split()) > 1 else r"(?!\s*" + ARTICLE_SUFFIXES + r"\b)"
    start_pattern = re.compile(
        ARTICLE_HEADING_PATTERN + number_and_suffix + r"(?!\d)" + excluded_suffix + HEADING_END_PATTERN,
        re.IGNORECASE,
    )
    occurrences = []
    for match in start_pattern.finditer(text):
        if is_reference(text, match.start()):
            continue
        next_article = next((candidate for candidate in NEXT_ARTICLE_PATTERN.finditer(text, match.end())
                             if not is_reference(text, candidate.start())), None)
        end = next_article.start() if next_article else len(text)
        context = text[max(0, match.start() - CONTEXT_BEFORE_CHARACTERS):match.start()]
        occurrences.append((context, text[match.start():end].strip()))
    return occurrences


def select_passage(page, article, heading=None, clause=None, quote=None):
    """No elegir la primera coincidencia arbitrariamente ni comparar fuera del inciso solicitado."""
    text = plain_text(page)
    candidates = [body for _, body in find_article(text, article)]
    if heading and heading.startswith("#"):
        anchors = list(re.finditer(r"""\b(?:id|name)\s*=\s*["']""" + re.escape(heading[1:]) + r"""["']""", page))
        if len(anchors) != 1:
            raise ValueError("Ancla inexistente o ambigua.")
        after = plain_text(page[page.index(">", anchors[0].end()) + 1:])
        candidates = [body for body in candidates if after.startswith(body)]
    elif heading:
        if text.count(heading) != 1:
            raise ValueError("Encabezado inexistente o ambiguo.")
        candidates = [body for body in candidates if body.startswith(heading)]
    if len(candidates) != 1:
        raise ValueError("Identificar de forma inequívoca el artículo y el anexo.")
    selected = candidates[0]
    if clause:
        labels = list(re.finditer(r"(?<!\S)(?:[a-z]|\d{1,3})[.)](?=\s)", selected, re.IGNORECASE))
        chosen = [index for index, label in enumerate(labels) if label.group() == clause]
        if len(chosen) != 1:
            raise ValueError("Identificar inequívocamente el inciso.")
        index = chosen[0]
        end = next((label.start() for label in labels[index + 1:]
                    if label.group()[0].isdigit() == clause[0].isdigit()), len(selected))
        selected = selected[labels[index].start():end].strip()
    if quote and " ".join(quote.split()) not in selected:
        raise ValueError("La cita no coincide con el pasaje seleccionado.")
    return selected


def main():
    parser = argparse.ArgumentParser(description="Muestra el texto literal de un artículo desde la fuente oficial.")
    parser.add_argument("url", help="URL oficial de la norma (InfoLEG, Normas GBA, etc.).")
    parser.add_argument("articulo", help='Número de artículo, con sufijo si corresponde: "44", "28 bis".')
    parser.add_argument("--max-caracteres", type=int, default=DEFAULT_MAX_CHARACTERS, help="Máximo de caracteres por aparición.")
    parser.add_argument("--pasaje", help="Encabezado literal o ancla #id que debe ser única.")
    parser.add_argument("--inciso", help="Rótulo literal del inciso, por ejemplo a).")
    parser.add_argument("--cita", help="Cita literal que debe encontrarse en el pasaje.")
    arguments = parser.parse_args()

    page = fetch_page(arguments.url)
    occurrences = find_article(plain_text(page), arguments.articulo)
    if arguments.pasaje or arguments.inciso or arguments.cita:
        try:
            selected = select_passage(page, arguments.articulo, arguments.pasaje, arguments.inciso, arguments.cita)
        except ValueError as error:
            print(str(error), file=sys.stderr)
            return 1
        occurrences = [("", selected)]
    print(f"Fuente: {arguments.url}")
    print(f"Consulta: {date.today():%d/%m/%Y}")
    if not occurrences:
        print(f"No se encontró el artículo {arguments.articulo}. Revisar la URL o el formato del número.")
        return 1
    print(f"Apariciones del artículo {arguments.articulo}: {len(occurrences)}")
    for index, (context, article_text) in enumerate(occurrences, start=1):
        print(f"\n--- Aparición {index} ---")
        print(f"[contexto previo] …{context}")
        print(article_text[:arguments.max_caracteres] + ("…" if len(article_text) > arguments.max_caracteres else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
