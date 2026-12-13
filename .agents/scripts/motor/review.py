"""Revisión independiente registrada en el análisis y vinculada a la versión examinada."""

import json
import re
from dataclasses import dataclass
from datetime import date, datetime, timezone

from .constants import ANALYSIS, BRIEF, CASES, CONTROL_FILE, HEADER_DOMICILE, PBA, PETITION_SECTIONS, SCHEMA
from .strategy import citation_errors, strategy_errors
from .territories import case_domains, catalog
from .storage import digest, inside, read_front_matter, read_json, write_json

REVIEW = re.compile(r"^```revision\s*\n(.*?)^```\s*$", re.M | re.S)
PENDING = re.compile(r"\[(?:COMPLETAR|FALTA|VERIFICAR)\b|<(?!/?(?:sup|sub|br|em|strong)\b)[^>\n]+>", re.I)
SECTION = re.compile(r"^##\s+([IVX]+(?: BIS)?)\.", re.M)
PETITION = re.compile(r"^\s*(\d+)[.)]\s+(.+)$", re.M)
PLATE = re.compile(r"\b(?:[A-Z]{2}\s?\d{3}\s?[A-Z]{2}|[A-Z]{3}\s?\d{3})\b")
CASE_ID = re.compile(r"\b\d{2,3}-\d{3}-\d{5,}-\d\b")
IDENTITY = ("acta", "titular", "dominio", "juzgado", "fecha_hecho")
PRIORITIES = ("principal", "subsidiario")


@dataclass(frozen=True)
class Finding:
    reason: str
    section: str = "revisión"
    file: str = ANALYSIS
    action: str = "Cotejar los originales y actualizar el análisis."
    severity: str = "crítico"

    def __str__(self):
        return f"{self.severity} · {self.file} · {self.section} · {self.reason} {self.action}"


def record(analysis):
    matches = REVIEW.findall(analysis)
    if len(matches) != 1:
        raise ValueError("Registrar una única segunda revisión en el análisis.")
    try:
        data = json.loads(matches[0])
    except json.JSONDecodeError as error:
        raise ValueError(f"Revisar el formato de la revisión en la línea {error.lineno}.") from error
    if not isinstance(data, dict):
        raise ValueError("La revisión debe ser un objeto.")
    return data


def section_at(text, offset):
    sections = SECTION.findall(text[:offset])
    return sections[-1] if sections else "encabezado"


def normalized(value):
    return " ".join(str(value).replace("*", "").casefold().split())


def compare_identity(path, text, fields, review):
    """Contrastar transcripción de originales, campos del análisis y referencias del escrito."""
    sources = review.get("documentos", {})
    if not sources or fields.get("documento_competencia") not in sources:
        yield Finding("Falta la evidencia de competencia.")
    for name, checksum in sources.items():
        shared = review.get("paginas_compartidas", {}).get(name)
        if shared:
            # Solo referencias declaradas a otra acta de la misma raíz de datos.
            if (
                path.parents[3].name != CASES
                or len(name.split("/")) != 4
                or not isinstance(shared, list)
                or not all(isinstance(number, int) and number > 0 for number in shared)
            ):
                yield Finding("Identificar las páginas y la carpeta de la evidencia compartida.")
                continue
            document = inside(path.parents[3], name)
        else:
            document = inside(path.parent, name)
        if (
            (not shared and document.parent != path.parent.resolve())
            or document.name in (BRIEF, ANALYSIS, CONTROL_FILE)
            or not document.is_file()
            or digest(document) != checksum
        ):
            yield Finding("Una evidencia está ausente o cambió después del cotejo.")
    values = review.get("cotejo", {})
    for field in IDENTITY:
        expected = fields.get(field)
        if not expected or normalized(expected) != normalized(values.get(field, "")):
            yield Finding(f"Falta cotejar o resolver la diferencia de {field}.", "identificación")
            continue
        display = date.fromisoformat(expected).strftime("%d/%m/%Y") if field == "fecha_hecho" else expected
        if normalized(display) not in normalized(text) and normalized(expected) not in normalized(text):
            yield Finding(f"No se pudo confirmar {field} en el escrito.", "identificación", BRIEF)
    header = SECTION.split(text, maxsplit=1)[0]
    person = normalized(fields.get("titular") or "")
    if not person or person not in normalized(header):
        yield Finding("Verificar el titular del encabezado.", "encabezado", BRIEF)
    expected_id = re.sub(r"\D", "", fields.get("dni") or "")
    identities = re.findall(
        r"\bD\.?N\.?I\.?\s*(?:N[º°o.]*)?\s*([\d.]+)", header.replace("*", ""), re.IGNORECASE
    )
    if not identities or expected_id and any(value.replace(".", "") != expected_id for value in identities):
        yield Finding("Revisar el documento de identidad.", "encabezado", BRIEF)
    domicile = HEADER_DOMICILE.get(fields.get("territorio") or PBA, HEADER_DOMICILE[PBA])
    if domicile not in normalized(header):
        yield Finding(f"Verificar el {domicile}.", "encabezado", BRIEF)
    court_folder = path.parent.parent.parent.name
    if court_folder.startswith(("faltas-", "jait-")) and not court_folder.startswith(
        str(fields.get("autoridad")) + "-"
    ):
        yield Finding("La autoridad no coincide con la carpeta del juzgado.", "identificación")
    if fields.get("acta") != path.parent.name:
        yield Finding("El acta difiere de la carpeta.", "identificación")
    for pattern, field in ((PLATE, "dominio"), (CASE_ID, "acta")):
        for match in pattern.finditer(text):
            if match.group().replace(" ", "") != (fields.get(field) or "").replace(" ", "").upper():
                yield Finding(f"Se menciona otro valor de {field}.", section_at(text, match.start()), BRIEF)
    for field in ("fecha_notificacion", "fecha_emision", "fecha_despacho"):
        if fields.get(field) != values.get(field):
            yield Finding(f"Discrepancia en {field}.", "fechas")


def check_petitions(text, review, territory=PBA):
    """Controla numeración y respaldo de los pedidos en la sección de petitorio de cada jurisdicción."""
    petition, subsidiary_section = PETITION_SECTIONS.get(territory, PETITION_SECTIONS[PBA])
    heading = re.search(rf"^##\s+{petition}\.", text, re.M)
    actual = PETITION.findall(text[heading.end() :]) if heading else []
    entries = review.get("pedidos", [])
    if not actual or [int(number) for number, _ in actual] != list(range(1, len(entries) + 1)):
        yield Finding("Revisar la numeración y el respaldo de cada pedido.", petition)
        return
    subsidiary = False
    for (number, wording), entry in zip(actual, entries):
        section = entry.get("seccion")
        kind = entry.get("tipo")
        if (
            not entry.get("fundamento")
            or section not in SECTION.findall(text[: heading.start()])
            or kind not in (*PRIORITIES, "tramite")
        ):
            yield Finding(f"Falta fundamentar el pedido {number}.", petition)
        if kind == "subsidiario":
            subsidiary = True
            if (
                not entry.get("condicion")
                or (subsidiary_section and section != subsidiary_section)
                or not re.search("subsid|rechazo|desestim", wording, re.I)
            ):
                yield Finding(f"El pedido {number} requiere condición y fundamento subsidiario.", subsidiary_section or petition)
        elif subsidiary and kind == "principal":
            yield Finding("Una petición principal sigue a una subsidiaria.", petition)


def delivery_findings(path):
    analysis = inside(path.parent, ANALYSIS)
    text = path.read_text(encoding="utf-8")
    for match in PENDING.finditer(text):
        yield Finding(
            f"Campo pendiente en la línea {text.count(chr(10), 0, match.start()) + 1}.",
            section_at(text, match.start()),
            BRIEF,
            "Completar o retirar la afirmación sin respaldo.",
        )
    if not analysis.is_file():
        yield Finding("Falta el análisis.")
        return
    fields = read_front_matter(analysis)
    if fields.get("esquema") != str(SCHEMA) or fields.get("alcance") != "descargo":
        yield Finding("Confirmar el alcance y completar el bloque de seguimiento.")
    try:
        data = record(analysis.read_text(encoding="utf-8"))
        if data.get("huella") != digest(path):
            yield Finding("El escrito cambió o falta su huella.", action="Repetir la segunda lectura.")
        yield from compare_identity(path, text, fields, data)
        yield from check_petitions(text, data, fields.get("territorio") or PBA)
        for error in citation_errors(
            text, analysis.read_text(encoding="utf-8"), data, case_domains(catalog(), fields)
        ):
            yield Finding(error, "fuentes")
        for error in strategy_errors(text, fields, data):
            yield Finding(error, "defensas")
        if not data.get("conclusion") or not isinstance(data.get("observaciones"), list):
            yield Finding("Falta la conclusión independiente o el registro de observaciones.")
        for item in data.get("observaciones", []):
            level = item.get("gravedad")
            if level not in ("critico", "importante", "menor") or not all(
                item.get(key) for key in ("evidencia", "consecuencia", "estado")
            ):
                yield Finding("Observación incompleta.")
            elif level != "menor" and (
                not item.get("decision")
                or item["estado"]
                not in (("corregido",) if level == "critico" else ("corregido", "justificado"))
            ):
                yield Finding("Queda un hallazgo sin resolver.", severity=level)
    except (TypeError, ValueError, AttributeError, KeyError) as error:
        yield Finding(
            "Datos de revisión inválidos o incompletos.",
            action=f"Verificar estructura y fechas ({type(error).__name__}).",
        )


def control(folder):
    return read_json(inside(folder, CONTROL_FILE), {})


def current_approval(folder):
    path = inside(folder, BRIEF)
    return path.is_file() and control(folder).get("aprobacion", {}).get("huella") == digest(path)


def approve(path):
    """Invocar al recibir la aprobación explícita del cliente para el escrito examinado."""
    from verificar_escritos import check_descargo

    path = path.resolve()
    if path.name != BRIEF:
        raise ValueError("Seleccioná el descargo del expediente.")
    before = digest(path)
    problems, _ = check_descargo(path, delivery=True)
    if problems or before != digest(path):
        raise ValueError("El escrito todavía requiere revisión. Ejecutá el control de entrega.")
    state = control(path.parent)
    state["aprobacion"] = {"huella": before, "fecha": datetime.now(timezone.utc).isoformat()}
    write_json(inside(path.parent, CONTROL_FILE), state)
    return {"aprobado": True}


def export_warnings(path):
    state = control(path.parent)
    if state.get("aprobacion") and not current_approval(path.parent):
        yield "La aprobación corresponde a otra versión del escrito."
    for filename in {
        path.with_suffix(".pdf").name,
        path.with_suffix(".docx").name,
        *state.get("exportaciones", {}),
    }:
        saved = state.get("exportaciones", {}).get(filename, {})
        artifact = inside(path.parent, filename)
        if artifact.exists() and saved.get("fuente", BRIEF) == path.name:
            if saved.get("huella") != digest(path) or saved.get("archivo") != digest(artifact):
                yield f"El {artifact.suffix.upper()[1:]} existente está desactualizado, editado o sin verificar."


def batch_readiness(space, cases):
    """Mostrar qué puede entregarse por acta, sin generar documentos ni sustituir la aprobación."""
    from verificar_escritos import check_descargo

    rows = []
    for relative in dict.fromkeys(cases):
        if len(relative.split("/")) != 3:
            raise ValueError("Usá una referencia de expediente con tres niveles.")
        folder = inside(space.cases, relative)
        brief = inside(folder, BRIEF)
        analysis = inside(folder, ANALYSIS)
        if analysis.is_file() and read_front_matter(analysis).get("alcance") == "analisis":
            rows.append({"acta": folder.name, "estado": "solo análisis", "motivos": []})
            continue
        problems, notices = check_descargo(brief, delivery=True)
        rows.append(
            {
                "acta": folder.name,
                "estado": "pendiente" if problems else "apto",
                "aprobado": current_approval(folder),
                "motivos": problems,
                "avisos": notices,
            }
        )
    return rows
