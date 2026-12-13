"""Cotejo de normas locales por partido, conducta y fecha, con suspensión acotada.

Cada entrada del registro (`territorios/ar-b/ordenanzas.json`) identifica organismo, norma,
artículo, enlace al pasaje, texto esperado, vigencia y fecha de consulta. Una fuente caída o un
texto que no coincide nunca se usa como cita verificada ni se completa con la norma de otro
partido: suspende solo la combinación de partido y conducta afectada.
"""

import html
import re
import unicodedata
import urllib.request
from dataclasses import dataclass
from datetime import date

VERIFIED = "verificada"
DIFFERENT = "texto-distinto"
UNREACHABLE = "fuente-inaccesible"
NOT_FOUND = "sin-norma-acreditada"
REQUIRED = ("partido", "conducta", "organismo", "norma", "articulo", "url", "texto", "vigencia_desde", "consulta")
TIMEOUT_SECONDS = 20
USER_AGENT = "Mozilla/5.0 (verificar-ordenanzas)"


@dataclass(frozen=True)
class Check:
    partido: str
    conducta: str
    estado: str
    detalle: str
    norma: str = ""
    url: str = ""


def _plain(text):
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return " ".join(text.split())


def download(url):
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return response.read().decode("utf-8", errors="replace")


def validate(entries):
    """Exigir los datos de trazabilidad de cada entrada y vigencias coherentes."""
    for number, entry in enumerate(entries, 1):
        missing = [key for key in REQUIRED if not entry.get(key)]
        if missing:
            raise ValueError(f"Entrada {number} de normas locales incompleta: {', '.join(missing)}.")
        if not entry["url"].startswith("https://"):
            raise ValueError(f"Entrada {number}: la fuente debe ser un enlace seguro.")
        start = date.fromisoformat(entry["vigencia_desde"])
        end = entry.get("vigencia_hasta")
        if end and date.fromisoformat(end) < start:
            raise ValueError(f"Entrada {number}: la vigencia termina antes de empezar.")
    return entries


def applicable(entries, partido, conducta, day):
    """La versión vigente a la fecha del hecho para ese partido y esa conducta, sin tomar otra jurisdicción."""
    candidates = [
        entry
        for entry in entries
        if entry["partido"] == partido
        and entry["conducta"] == conducta
        and date.fromisoformat(entry["vigencia_desde"]) <= day
        and (not entry.get("vigencia_hasta") or day <= date.fromisoformat(entry["vigencia_hasta"]))
    ]
    if len(candidates) == 1:
        return candidates[0], ""
    if not candidates:
        return None, "No hay una norma local acreditada vigente a la fecha del hecho."
    return None, "Hay más de una versión vigente a esa fecha. Resolver la modificación antes de citar."


def verify(entry, fetch=download):
    """Descargar el pasaje y comprobar el texto esperado. Nunca convierte una falla en verificación."""
    try:
        content = _plain(fetch(entry["url"]))
    except (OSError, ValueError) as error:
        return Check(entry["partido"], entry["conducta"], UNREACHABLE, f"Fuente inaccesible: {type(error).__name__}.", entry["norma"], entry["url"])
    if _plain(entry["texto"]) not in content:
        return Check(entry["partido"], entry["conducta"], DIFFERENT, "El texto publicado no coincide con el registrado.", entry["norma"], entry["url"])
    return Check(entry["partido"], entry["conducta"], VERIFIED, "Texto cotejado en la fuente oficial.", entry["norma"], entry["url"])


def check_case(entries, partido, conducta, day, fetch=download):
    """Cotejar la norma aplicable a un expediente concreto."""
    entry, reason = applicable(entries, partido, conducta, day)
    if not entry:
        return Check(partido, conducta, NOT_FOUND, reason)
    return verify(entry, fetch)


def apply_suspensions(organs, checks):
    """Suspender en el registro de órganos solo las combinaciones cuyo cotejo falló, y levantar las verificadas.

    `check.partido` identifica el partido (órganos municipales) o el id del órgano (sedes provinciales
    y órganos de la Ciudad, que no dependen de un partido).
    """
    by_key = {}
    for item in organs["organos"]:
        for key in {item.get("partido"), item["id"]} - {None, ""}:
            by_key.setdefault(key, []).append(item)
    for check in checks:
        for organ in by_key.get(check.partido, []):
            suspended = organ.setdefault("suspendidas", {})
            if check.estado == VERIFIED:
                suspended.pop(check.conducta, None)
            else:
                suspended[check.conducta] = f"{check.detalle} {check.norma}".strip()
    return organs
