"""Control de forma del escrito de la Ciudad Autónoma de Buenos Aires (módulo ar-c).

No reutiliza las fórmulas bonaerenses: el destinatario es el Controlador Administrativo de
Faltas, la primera presentación constituye domicilio legal en la Ciudad y dirección electrónica
(Ley 1217, art. 16) y solo se admiten dominios nacionales y de la Ciudad.
"""

import re

from .constants import ANALYSIS, CABA
from .dominios import for_territory
from .pba import MARKDOWN_EMPHASIS_PATTERN, PENDING_CITATION_PATTERN, PENDING_DATA_PATTERN, link_problems

FIRST_SECTION = re.compile(r"^##\s+I\.", re.MULTILINE)
SECTION = re.compile(r"^##\s+([IVX]+)\.", re.MULTILINE)
REQUIRED_SECTIONS = ("I", "II", "III", "IV", "V")
RECIPIENT = ("CONTROLADOR/A ADMINISTRATIVO/A DE FALTAS", "UNIDAD ADMINISTRATIVA DE CONTROL DE FALTAS", "CIUDAD AUTÓNOMA DE BUENOS AIRES")
ACT_FORMULA = "en el acta de infracción número {acta}"
CLOSING = "Saludo a Ud. atentamente."
# Fórmulas y normas de la Provincia que nunca deben aparecer en un escrito de la Ciudad.
FOREIGN = {
    "destinatario bonaerense": re.compile(r"JUEZ ADMINISTRATIVO DE INFRACCIONES", re.IGNORECASE),
    "jurisdicción bonaerense": re.compile(r"PROVINCIA DE BUENOS AIRES\s*–\s*JURISDICCI", re.IGNORECASE),
    # Solo como cita normativa: el mismo número dentro de un DNI, un acta o un dominio no es una referencia.
    "Ley 13.927": re.compile(r"\bley\s+(?:provincial\s+)?(?:n[°º.]*\s*)?13\.?927\b", re.IGNORECASE),
    "Decreto 532/09": re.compile(r"\bdecreto\s+(?:reglamentario\s+)?(?:n[°º.]*\s*)?532/0?9\b", re.IGNORECASE),
    "Decreto-Ley 8751/77": re.compile(r"\b(?:decreto[\s-]*ley|d\.?\s?l\.?)\s+(?:n[°º.]*\s*)?8\.?751\b", re.IGNORECASE),
}
ANNEX = re.compile(r"^\|.*\|\s*Fuente oficial\s*\|\s*$|ANEXO\s+—\s+Normativa", re.MULTILINE | re.IGNORECASE)


def check_descargo(path, domains=None):
    """Devuelve (problemas, avisos) de un descargo de la Ciudad."""
    text = path.read_text(encoding="utf-8")
    problems, notices = [], []
    first = FIRST_SECTION.search(text)
    header = text[: first.start()] if first else text
    plain = " ".join(MARKDOWN_EMPHASIS_PATTERN.sub("", header).split())
    problems += [f'falta "{phrase}" en el destinatario' for phrase in RECIPIENT if phrase not in plain]
    if not re.search(r"^\*\*S/D\*\*\s*$", header, re.MULTILINE):
        problems.append("el encabezado debe incluir S/D en negrita")
    if "Por la presente, yo," not in plain or "me presento y digo" not in plain:
        problems.append('la presentación va en primera persona: "Por la presente, yo, ... me presento y digo"')
    if ACT_FORMULA.format(acta=path.parent.name) not in plain:
        problems.append(f'el encabezado debe decir "{ACT_FORMULA.format(acta=path.parent.name)}"')
    if not re.search(r"domicilio legal en (?!<|\[COMPLETAR)", plain, re.IGNORECASE):
        problems.append("constituir domicilio legal en la Ciudad (Ley 1217, art. 16)")
    if not re.search(r"direcci[oó]n electr[oó]nica en (?!<|\[COMPLETAR)", plain, re.IGNORECASE):
        problems.append("constituir una dirección electrónica personal (Ley 1217, art. 16)")
    problems += [f"el escrito de la Ciudad no puede usar {name}" for name, pattern in FOREIGN.items() if pattern.search(text)]
    sections = set(SECTION.findall(text))
    problems += [f"falta la sección {section}." for section in REQUIRED_SECTIONS if section not in sections]
    if not text.rstrip().endswith(CLOSING):
        problems.append(f'el escrito termina con "{CLOSING}"')
    if ANNEX.search(text):
        problems.append("el descargo no lleva anexo ni tabla de fuentes: van en analisis.md")
    if PENDING_CITATION_PATTERN.search(text):
        problems.append("queda una cita marcada [VERIFICAR]")
    problems += link_problems(text, path.parent / ANALYSIS, domains or for_territory(CABA))
    pending = len(PENDING_DATA_PATTERN.findall(text))
    if pending:
        notices.append(f"{pending} [COMPLETAR] pendiente(s): informarlos al usuario")
    return problems, notices
