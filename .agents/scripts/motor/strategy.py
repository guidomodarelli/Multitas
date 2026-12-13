"""Controles reproducibles sobre la matriz jurídica. El juicio de aplicabilidad queda en la revisión."""

import re
from datetime import date
from urllib.parse import unquote, urlsplit

from .pba import MARKDOWN_LINK_URL_PATTERN, OFFICIAL_DOMAINS

PASSAGE = re.compile(
    r"\bart(?:[ií]culo|\.)\s*(\d+(?:\s+(?:bis|ter|quater|quinquies|sexies))?)\b", re.IGNORECASE
)
STRENGTHS = {"alta", "media", "baja", "insuficiente"}
SOURCE_FIELDS = ("norma", "articulo", "cuerpo", "version", "consulta", "url", "texto", "criterio")
ARGUMENT_FIELDS = ("id", "cargo", "hecho", "pagina", "prueba", "objecion", "solidez", "decision", "motivo")


def citation_errors(text, analysis, review, domains=OFFICIAL_DOMAINS):
    """Exigir la URL completa, el artículo, la decisión temporal y el contraste del texto."""
    sources = review.get("fuentes", [])
    urls = set(MARKDOWN_LINK_URL_PATTERN.findall(text))
    table = analysis.partition("Fuentes normativas verificadas")[2].partition("```revision")[0]
    registered = {entry.get("url") for entry in sources}
    if not urls:
        yield "Faltan los enlaces a los pasajes citados."
    for url in sorted(urls - registered):
        article = PASSAGE.search(unquote(urlsplit(url).fragment))
        detail = f"artículo {article[1]}" if article else "identificar el ancla o el inciso"
        line = text.count(chr(10), 0, text.index(url)) + 1
        yield f"Faltan pasajes en la revisión. Línea {line} del escrito, {detail}."
    for number, source in enumerate(sources, 1):
        if not all(source.get(key) for key in SOURCE_FIELDS):
            yield f"Fuente {number} sin datos de versión, pasaje o fundamento."
            continue
        if source.get("estado", "verificada") != "verificada":
            yield f"La fuente {number} está pendiente de verificación."
        url = source["url"]
        parts = urlsplit(url)
        if parts.hostname not in domains or parts.username or parts.scheme != "https":
            yield f"Fuente {number} sin origen oficial seguro."
        if not any(url in line.split() for line in table.splitlines() if line.startswith("|")):
            yield f"Falta el enlace preciso de la fuente {number} en la tabla."
        fragment = unquote(parts.fragment)
        if not fragment and not source.get("limitacion"):
            yield f"Falta el destino preciso de la fuente {number} o su limitación."
        match = PASSAGE.search(fragment)
        if match and match[1].casefold() != str(source["articulo"]).casefold():
            yield f"El fragmento de la fuente {number} identifica otro artículo."
        if source.get("version_hecho", source["version"]) != source["version"] and not source.get(
            "aplicabilidad"
        ):
            yield f"Resolver la vigencia temporal de la fuente {number}."
        if date.fromisoformat(source["consulta"]) > date.today():
            yield f"La consulta de la fuente {number} figura en el futuro."
        citation = source.get("cita")
        if citation:
            verbatim = " ".join(citation.split())
            if verbatim not in " ".join(source["texto"].split()) or verbatim not in " ".join(text.split()):
                yield f"La cita literal de la fuente {number} difiere del original o del escrito."


def strategy_errors(text, fields, review):
    """Conectar cada cargo y cada petición con fundamentos que sobrevivieron al cotejo."""
    charges = {name.strip() for name in fields.get("tipo_infraccion", "").split(",")}
    decisions = review.get("defensas", [])
    if not charges or {item["cargo"] for item in decisions} != charges:
        yield "Falta evaluar por separado cada cargo del expediente."
    included, identifiers = set(), set()
    for item in decisions:
        if not all(item.get(key) for key in ARGUMENT_FIELDS) or item["id"] in identifiers:
            yield "Completar los hechos, contraargumentos y motivos de cada ficha única."
            continue
        identifiers.add(item["id"])
        if item["solidez"] not in STRENGTHS or item["decision"] not in {"incluir", "descartar"}:
            yield "Revisar la solidez y decisión de la defensa."
        if item["decision"] == "incluir":
            included.add(item["id"])
            if (
                item["solidez"] == "insuficiente"
                or not item.get("seccion")
                or f"## {item['seccion']}." not in text
            ):
                yield "El argumento seleccionado carece de respaldo o de apartado."
            if not item.get("fuente") or item["fuente"] not in {
                entry.get("url") for entry in review.get("fuentes", [])
            }:
                yield "La defensa no tiene una fuente cotejada."
            equipment = review.get("control_equipo")
            if (
                item["cargo"] == "velocidad"
                and item.get("supuesto") == "sin-verificacion"
                and isinstance(equipment, dict)
                and equipment.get("estado") == "compatible"
            ):
                yield "Hay un certificado compatible. Descartar la alegación de verificación inexistente."
    linked = set()
    for request in review.get("pedidos", []):
        if request.get("tipo") == "tramite":
            continue
        arguments = {request.get("defensa"), *request.get("apoyos", [])}
        if not arguments <= included:
            yield "Un pedido remite a una defensa ausente o descartada."
        linked.update(arguments)
    if included - linked:
        yield "Hay defensas incluidas sin pedido asociado. Revisar el petitorio y los apoyos de cada solicitud."

    if "velocidad" in charges and not all(review.get(key) for key in ("control_equipo", "senalizacion")):
        yield "Completar el control del equipo y de la señalización."
