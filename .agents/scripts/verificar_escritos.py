"""Verifica que los descargos cumplan la regla .agents/rules/redaccion-escrito.md.

Controla en cada juzgados/<juzgado>/<persona>/<acta>/descargo.md:
  - Encabezado: título, fórmula "en la causa de referencia a acta de infracción número <acta>" con el
    número de la carpeta, sin domicilio procesal, electrónico ni patrocinio, y sin [COMPLETAR].
  - Estructura: secciones I a X (la VII, prescripción, es opcional).
  - Cierre: las dos líneas obligatorias después del petitorio y antes del anexo, sin "Proveer de
    conformidad", "SERÁ JUSTICIA", línea de firma ni bloque final de DNI.
  - Citas: ningún [VERIFICAR].
  - Links: dominios oficiales; las normas enlazadas en el cuerpo coinciden con las del anexo; los
    fragmentos #:~:text= son solo encabezados (cortos y sin rangos).
Informa los [COMPLETAR] que quedan fuera del encabezado (no es un error).

Uso (desde la raíz del proyecto, con cualquier Python 3.10 o superior):
  python .agents/scripts/verificar_escritos.py [descargo.md ...]
Sin argumentos revisa todos los descargos de juzgados/. Sale con 1 si algún escrito no cumple.
"""
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CASES_DIRECTORY = PROJECT_ROOT / "juzgados"
DESCARGO_FILE_NAME = "descargo.md"
TITLE_PATTERN = re.compile(r"formula\s+descargo", re.IGNORECASE)
FIRST_SECTION_PATTERN = re.compile(r"^##\s+I\.", re.MULTILINE)
SECTION_PATTERN = re.compile(r"^##\s+([IVX]+)\.", re.MULTILINE)
REQUIRED_SECTIONS = ("I", "II", "III", "IV", "V", "VI", "VIII", "IX", "X")
ANNEX_PATTERN = re.compile(r"^(?:##\s*|\*\*)?ANEXO\s+—\s+Normativa citada", re.MULTILINE | re.IGNORECASE)
PETITION_PATTERN = re.compile(r"^##\s+X\.", re.MULTILINE)
FORBIDDEN_HEADER_PATTERNS = {
    "domicilio procesal o constituido": re.compile(r"domicilio\s+(procesal|constituido)", re.IGNORECASE),
    "domicilio electrónico": re.compile(r"domicilio\s+electr[oó]nico", re.IGNORECASE),
    "patrocinio letrado": re.compile(r"patrocinio", re.IGNORECASE),
    "marcador [COMPLETAR]": re.compile(r"\[COMPLETAR", re.IGNORECASE),
}
CAUSE_FORMULA = "en la causa de referencia a acta de infracción número {acta}"
CLOSING_LINES = ("A la espera de una resolución favorable a lo solicitado.", "Saluda a Ud. Atentamente")
FORBIDDEN_CLOSING_PATTERNS = {
    '"Proveer de conformidad"': re.compile(r"proveer\s+de\s+conformidad", re.IGNORECASE),
    '"SERÁ JUSTICIA"': re.compile(r"ser[áa]\s+justicia", re.IGNORECASE),
    "línea de firma": re.compile(r"^\s*_{5,}\s*$", re.MULTILINE),
}
MARKDOWN_EMPHASIS_PATTERN = re.compile(r"\*{1,2}|_{1,2}(?=\S)|(?<=\S)_{1,2}")
PENDING_CITATION_PATTERN = re.compile(r"\[VERIFICAR", re.IGNORECASE)
PENDING_DATA_PATTERN = re.compile(r"\[COMPLETAR", re.IGNORECASE)
MARKDOWN_LINK_URL_PATTERN = re.compile(r"\]\((https?://[^)\s]+)\)")
BARE_URL_PATTERN = re.compile(r"https?://[^\s|)<>\]]+")
OFFICIAL_DOMAINS = (
    "servicios.infoleg.gob.ar", "www.infoleg.gob.ar", "infoleg.gob.ar",
    "www.argentina.gob.ar", "argentina.gob.ar", "normas.gba.gob.ar",
    "sj.csjn.gov.ar", "juba.scba.gov.ar",
)
TEXT_FRAGMENT_MARKER = "#:~:text="
# Un encabezado de artículo, inciso o ley entra holgado en este largo; un texto citado no.
MAX_TEXT_FRAGMENT_LENGTH = 60


def base_url(url):
    """URL sin fragmento (#...), para comparar el cuerpo con el anexo."""
    return url.split("#", 1)[0]


def link_problems(body, annex):
    problems = []
    body_urls = MARKDOWN_LINK_URL_PATTERN.findall(body)
    annex_urls = BARE_URL_PATTERN.findall(annex)
    for url in body_urls + annex_urls:
        host = urlsplit(url).hostname or ""
        if host not in OFFICIAL_DOMAINS:
            problems.append(f"link a un dominio no oficial: {url}")
        if TEXT_FRAGMENT_MARKER in url:
            fragment = unquote(url.split(TEXT_FRAGMENT_MARKER, 1)[1])
            if "," in fragment or len(fragment) > MAX_TEXT_FRAGMENT_LENGTH:
                problems.append(
                    f"el fragmento '{fragment[:80]}' debe ser solo el encabezado del pasaje "
                    f"(hasta {MAX_TEXT_FRAGMENT_LENGTH} caracteres, sin rangos con coma)"
                )
    body_norms, annex_norms = {base_url(url) for url in body_urls}, {base_url(url) for url in annex_urls}
    for url in sorted(body_norms - annex_norms):
        problems.append(f"norma enlazada en el cuerpo y ausente del anexo: {url}")
    for url in sorted(annex_norms - body_norms):
        problems.append(f"norma del anexo sin link en el cuerpo: {url}")
    return problems


def check_descargo(path):
    """Devuelve (problemas, avisos) de un descargo."""
    text = path.read_text(encoding="utf-8")
    problems, notices = [], []
    acta = path.parent.name
    first_section = FIRST_SECTION_PATTERN.search(text)
    header = text[: first_section.start()] if first_section else text
    if not TITLE_PATTERN.search(header):
        problems.append('falta el título "Formula descargo. Plantea nulidad. Ofrece prueba"')
    plain_header = " ".join(MARKDOWN_EMPHASIS_PATTERN.sub("", header).split())
    if CAUSE_FORMULA.format(acta=acta) not in plain_header:
        problems.append(f'el encabezado debe decir "{CAUSE_FORMULA.format(acta=acta)}"')
    problems += [f"el encabezado no puede incluir {name}" for name, pattern in FORBIDDEN_HEADER_PATTERNS.items() if pattern.search(header)]

    sections = set(SECTION_PATTERN.findall(text))
    problems += [f"falta la sección {section}." for section in REQUIRED_SECTIONS if section not in sections]

    annex_match = ANNEX_PATTERN.search(text)
    if not annex_match:
        problems.append('falta el anexo "ANEXO — Normativa citada: textos oficiales consultados (<fecha>)"')
    body, annex = (text[: annex_match.start()], text[annex_match.start():]) if annex_match else (text, "")
    petition = PETITION_PATTERN.search(body)
    closing_zone = body[petition.start():] if petition else body
    flat_closing = " ".join(closing_zone.split())
    if not all(line in flat_closing for line in CLOSING_LINES):
        problems.append('el cierre debe tener "A la espera de una resolución favorable a lo solicitado." y "Saluda a Ud. Atentamente" antes del anexo')
    # Las fórmulas prohibidas se buscan en todo lo que sigue al petitorio, también después del anexo.
    after_petition = text[petition.start():] if petition else text
    problems += [f"el cierre no puede incluir {name}" for name, pattern in FORBIDDEN_CLOSING_PATTERNS.items() if pattern.search(after_petition)]

    if PENDING_CITATION_PATTERN.search(text):
        problems.append("queda una cita marcada [VERIFICAR]: verificarla en la fuente oficial")
    problems += link_problems(body, annex)
    pending = len(PENDING_DATA_PATTERN.findall(text))
    if pending:
        notices.append(f"{pending} [COMPLETAR] pendiente(s) fuera del encabezado: informarlos al usuario")
    return problems, notices


def main(arguments):
    paths = [Path(argument).resolve() for argument in arguments] or sorted(CASES_DIRECTORY.glob(f"*/*/*/{DESCARGO_FILE_NAME}"))
    failed = False
    for path in paths:
        problems, notices = check_descargo(path)
        relative = path.relative_to(PROJECT_ROOT) if path.is_relative_to(PROJECT_ROOT) else path
        status = "OK" if not problems else "NO CUMPLE"
        print(f"{status}: {relative}")
        for problem in problems:
            print(f"  - {problem}")
        for notice in notices:
            print(f"  · {notice}")
        failed = failed or bool(problems)
    if not paths:
        print("No hay descargos para verificar.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
