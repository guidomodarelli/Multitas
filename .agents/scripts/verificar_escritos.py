"""Verifica que los descargos cumplan la regla .agents/rules/redaccion-escrito.md.

Controla en cada juzgados/<juzgado>/<persona>/<acta>/descargo.md:
  - Encabezado: fórmula "en la causa de referencia a acta de infracción número <acta>" con el
    número de la carpeta, destinatario y jurisdicción, S/D en negrita, "Por la presente, yo," y "me presento y digo", sin domicilio procesal, electrónico ni patrocinio, y sin [COMPLETAR].
  - Estructura: secciones I a X (la VII es opcional; la VIII puede omitirse por autorización
    expresa del usuario registrada en el bloque inicial de seguimiento del análisis).
  - Cierre: las dos líneas obligatorias después del petitorio; el escrito termina ahí, sin anexo de
    normativa, tabla de fuentes, "Proveer de conformidad", "SERÁ JUSTICIA", línea de firma ni bloque de DNI.
  - Citas: ningún [VERIFICAR].
  - Links: dominios oficiales; fragmentos #:~:text= que son solo encabezados (cortos y sin rangos); cada
    norma enlazada figura en la tabla "Fuentes normativas verificadas" del analisis.md de la misma carpeta.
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
ANALYSIS_FILE_NAME = "analisis.md"
FIRST_SECTION_PATTERN = re.compile(r"^##\s+I\.", re.MULTILINE)
SECTION_PATTERN = re.compile(r"^##\s+([IVX]+)\.", re.MULTILINE)
REQUIRED_SECTIONS = ("I", "II", "III", "IV", "V", "VI", "VIII", "IX", "X")
ANNEX_PATTERN = re.compile(r"^(?:##\s*|\*\*)?ANEXO\s+—\s+Normativa citada", re.MULTILINE | re.IGNORECASE)
SOURCE_TABLE_PATTERN = re.compile(r"^\|.*\|\s*Fuente oficial\s*\|\s*$", re.MULTILINE | re.IGNORECASE)
SOURCES_HEADING_PATTERN = re.compile(r"Fuentes normativas verificadas", re.IGNORECASE)
PETITION_PATTERN = re.compile(r"^##\s+X\.", re.MULTILINE)
FORBIDDEN_HEADER_PATTERNS = {
    "domicilio procesal o constituido": re.compile(r"domicilio\s+(procesal|constituido)", re.IGNORECASE),
    "domicilio electrónico": re.compile(r"domicilio\s+electr[oó]nico", re.IGNORECASE),
    "patrocinio letrado": re.compile(r"patrocinio", re.IGNORECASE),
    "marcador [COMPLETAR]": re.compile(r"\[COMPLETAR", re.IGNORECASE),
}
CAUSE_FORMULA = "en la causa de referencia a acta de infracción número {acta}"
CLOSING_LINES = ("A la espera de una resolución favorable a lo solicitado.", "Saludo a Ud. Atentamente")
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
    "www.inti.gob.ar", "inti.gob.ar",
    "sj.csjn.gov.ar", "juba.scba.gov.ar",
)
TEXT_FRAGMENT_MARKER = "#:~:text="
# Un encabezado (con su sufijo o la referencia que trae, p. ej. "ARTÍCULO 28 (refiere a los artículos 51 y 52 de la
# Ley Nacional Nº 24.449)") entra en este largo; un pasaje citado completo no.
MAX_TEXT_FRAGMENT_LENGTH = 100
# En la directiva de texto, una coma sin codificar separa el inicio y el fin de un rango.
TEXT_RANGE_SEPARATOR = ","


def base_url(url):
    """URL sin fragmento (#...), para comparar los links del descargo con las fuentes del análisis."""
    return url.split("#", 1)[0]


def link_problems(text, analysis_path):
    """Problemas de los links del descargo y de su registro en la tabla de fuentes del análisis."""
    problems = []
    descargo_urls = MARKDOWN_LINK_URL_PATTERN.findall(text)
    for url in descargo_urls:
        host = urlsplit(url).hostname or ""
        if host not in OFFICIAL_DOMAINS:
            problems.append(f"link a un dominio no oficial: {url}")
        if TEXT_FRAGMENT_MARKER in url:
            raw_fragment = url.split(TEXT_FRAGMENT_MARKER, 1)[1]
            fragment = unquote(raw_fragment)
            if TEXT_RANGE_SEPARATOR in raw_fragment or len(fragment) > MAX_TEXT_FRAGMENT_LENGTH:
                problems.append(
                    f"el fragmento '{fragment[:80]}' debe ser solo el encabezado del pasaje "
                    f"(hasta {MAX_TEXT_FRAGMENT_LENGTH} caracteres, sin rangos con coma)"
                )
    if not analysis_path.is_file():
        problems.append(f"falta {ANALYSIS_FILE_NAME} con la tabla \"Fuentes normativas verificadas\" de las normas citadas")
        return problems
    analysis = analysis_path.read_text(encoding="utf-8")
    sources_heading = SOURCES_HEADING_PATTERN.search(analysis)
    registered = {base_url(url) for url in BARE_URL_PATTERN.findall(analysis[sources_heading.start():])} if sources_heading else set()
    for url in sorted({base_url(url) for url in descargo_urls} - registered):
        problems.append(f"norma enlazada en el descargo y ausente de \"Fuentes normativas verificadas\" de {ANALYSIS_FILE_NAME}: {url}")
    return problems


def check_descargo(path):
    """Devuelve (problemas, avisos) de un descargo."""
    text = path.read_text(encoding="utf-8")
    problems, notices = [], []
    acta = path.parent.name
    first_section = FIRST_SECTION_PATTERN.search(text)
    header = text[: first_section.start()] if first_section else text
    plain_header = " ".join(MARKDOWN_EMPHASIS_PATTERN.sub("", header).split())
    if CAUSE_FORMULA.format(acta=acta) not in plain_header:
        problems.append(f'el encabezado debe decir "{CAUSE_FORMULA.format(acta=acta)}"')
    if "me presento y digo" not in plain_header:
        problems.append('el encabezado debe estar en primera persona: "me presento y digo"')
    if "SEÑOR JUEZ ADMINISTRATIVO DE INFRACCIONES DE TRÁNSITO" not in plain_header:
        problems.append("falta la fórmula obligatoria de destinatario del encabezado")
    jurisdiction = re.search(r"PROVINCIA DE BUENOS AIRES – JURISDICCIÓN ([^\n]+)", header)
    if not jurisdiction or not jurisdiction.group(1).strip(" *") or "<" in jurisdiction.group(1):
        problems.append("falta la jurisdicción concreta en el encabezado obligatorio")
    if not re.search(r"^\*\*S/D\*\*\s*$", header, re.MULTILINE):
        problems.append("el encabezado debe incluir S/D en negrita")
    if "Por la presente, yo," not in plain_header:
        problems.append('la presentación debe comenzar con "Por la presente, yo,"')
    problems += [f"el encabezado no puede incluir {name}" for name, pattern in FORBIDDEN_HEADER_PATTERNS.items() if pattern.search(header)]

    sections = set(SECTION_PATTERN.findall(text))
    analysis_path = path.parent / ANALYSIS_FILE_NAME
    omit_proof = False
    if analysis_path.is_file():
        analysis = analysis_path.read_text(encoding="utf-8")
        tracking = re.match(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|$)", analysis, re.DOTALL)
        omit_proof = bool(tracking and re.search(
            r"^omitir_acapite_prueba: autorizado-por-usuario$", tracking.group(1), re.MULTILINE
        ))
    problems += [
        f"falta la sección {section}." for section in REQUIRED_SECTIONS
        if section not in sections and not (section == "VIII" and omit_proof)
    ]

    if ANNEX_PATTERN.search(text) or SOURCE_TABLE_PATTERN.search(text):
        problems.append("el descargo no lleva anexo de normativa ni tabla de fuentes: las fuentes van en analisis.md")
    petition = PETITION_PATTERN.search(text)
    after_petition = text[petition.start():] if petition else text
    if not all(line in " ".join(after_petition.split()) for line in CLOSING_LINES):
        problems.append('el cierre debe tener "A la espera de una resolución favorable a lo solicitado." y "Saludo a Ud. Atentamente"')
    elif CLOSING_LINES[-1] in text and text.split(CLOSING_LINES[-1], 1)[1].replace("&nbsp;", "").strip():
        problems.append('el escrito debe terminar con el cierre: no puede haber contenido después de "Saludo a Ud. Atentamente"')
    problems += [f"el cierre no puede incluir {name}" for name, pattern in FORBIDDEN_CLOSING_PATTERNS.items() if pattern.search(after_petition)]

    if PENDING_CITATION_PATTERN.search(text):
        problems.append("queda una cita marcada [VERIFICAR]: verificarla en la fuente oficial")
    problems += link_problems(text, path.parent / ANALYSIS_FILE_NAME)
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
