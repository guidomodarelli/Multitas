"""Descarga solo catálogos públicos. El cotejo por equipo se hace localmente."""

import csv
import hashlib
import io
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone

METROLOGY = "https://www.argentina.gob.ar/economia/industria-y-comercio/metrologia-legal/cinemometro"
RADARS = "https://www.argentina.gob.ar/seguridadvial/radares-autorizados"
INTI = "https://www.inti.gob.ar/areas/metrologia-y-calidad/metrologia/metrologia-legal/instrumentos-verificados"
MODEL = (
    "https://www.argentina.gob.ar/servicio/consultar-la-aprobacion-y-legalidad-de-los-instrumentos-de-medicion"
)
SHEETS = "https://docs.google.com/spreadsheets/d/"
MAX_RESPONSE = 32 * 1024 * 1024
TIMEOUT_SECONDS = 12
ATTEMPTS = 2
PENDING = "pendiente de cotejo manual"
NOT_AVAILABLE = "fuente inaccesible"
DATE = re.compile(r"\b\d{1,2}/\d{1,2}/\d{4}\b")


def fetch(url):
    for attempt in range(ATTEMPTS):
        try:
            request = urllib.request.Request(
                url, headers={"User-Agent": "AsistenteDescargos/1.0 (consulta de registros publicos)"}
            )
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                content = response.read(MAX_RESPONSE + 1)
                if len(content) > MAX_RESPONSE:
                    raise ValueError("El registro supera el límite de descarga.")
                return content
        except OSError:
            if attempt == ATTEMPTS - 1:
                raise
            time.sleep(1)


def sheet_url(html):
    identifier = re.search(r'"idSpread"\s*:\s*"([a-zA-Z0-9_-]+)"', html)
    title = re.search(r'"hojaNombre"\s*:\s*"([^"]+)"', html)
    if not identifier or not title:
        raise ValueError("El portal cambió de formato.")
    parameters = urllib.parse.urlencode({"tqx": "out:csv", "sheet": title[1], "headers": 1})
    return SHEETS + identifier[1] + "/gviz/tq?" + parameters


def normalize(value):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", str(value).lower()))


def normalize_words(value):
    """Conservar los límites entre números para que «Ruta 1» no coincida con «Ruta 100»."""
    plain = unicodedata.normalize("NFKD", value.casefold()).encode("ascii", "ignore").decode()
    return " " + " ".join(re.findall(r"[a-z]+|[0-9]+", plain)) + " "


def sheet_rows(content):
    rows = csv.reader(io.StringIO(content.decode("utf-8-sig")), strict=True)
    header = [normalize(name.removeprefix("filtro-")) for name in next(rows, [])]
    if "serie" not in header:
        raise ValueError("El registro no identifica la serie.")
    for row in rows:
        item = {key: value.strip() for key, value in zip(header, row) if key}
        if item.get("serie") and normalize(item["serie"]) not in ("serie", "nserie"):
            yield item


def historical_rows(content):
    import pymupdf

    with pymupdf.open(stream=content, filetype="pdf") as document:
        for page in document:
            for line in page.get_text(sort=True).splitlines():
                columns = re.split(r"\s{3,}", line.strip())
                if len(columns) == 6 and DATE.fullmatch(columns[4]):
                    yield dict(
                        marca=columns[0],
                        modelo=columns[1],
                        serie=columns[2],
                        ubicacion=columns[3],
                        verificacion=columns[4],
                        pagina=page.number + 1,
                    )


def match_equipment(rows, query):
    """Una coincidencia de serie aislada o de fecha de control nunca prueba vigencia."""
    serial = normalize(query.get("serie", ""))
    if not serial:
        raise ValueError("Falta identificar el equipo.")
    day = date.fromisoformat(query["fecha_hecho"])
    found, count = [], 0
    for row in rows:
        count += 1
        if normalize(row["serie"]) != serial:
            continue
        location = normalize_words(
            " ".join(row.get(field, "") for field in ("ubicacion", "ruta", "km", "municipio", "sentido"))
        )
        checks = {
            key: bool(normalize(query.get(key, ""))) and normalize(query[key]) == normalize(row.get(key, ""))
            for key in ("marca", "modelo")
        }
        for key in ("lugar", "sentido"):
            checks[key] = bool(normalize(query.get(key, ""))) and normalize_words(query[key]) in location
        interval = DATE.findall(row.get("vigencia", ""))
        checks["fecha"] = None
        if len(interval) == 2:
            start, end = [datetime.strptime(value, "%d/%m/%Y").date() for value in interval]
            checks["fecha"] = start <= day <= end
        found.append({"fila": row, "coincide": checks})
    if not count:
        raise ValueError("Sin filas comprobables. Verificar el formato.")
    status = "sin resultados"
    if found:
        status = "exacta" if any(all(item["coincide"].values()) for item in found) else "parcial"
    return {"estado": status, "coincidencias": found, "filas": count}


def registry_report(query, download=fetch):
    """Volver a descubrir los listados desde los portales en cada consulta, sin enviar parámetros del caso."""
    results = []
    parameters = {
        key: query[key]
        for key in ("marca", "modelo", "serie", "lugar", "sentido", "fecha_hecho")
        if key in query
    }
    if not normalize(parameters.get("serie", "")) or not parameters.get("fecha_hecho"):
        raise ValueError("Se requieren serie y fecha del hecho.")
    date.fromisoformat(parameters["fecha_hecho"])

    def consult(category, url, limitation, mode="planilla"):
        result = dict(
            tipo=category,
            url=url,
            consulta=datetime.now(timezone.utc).isoformat(),
            parametros=parameters,
            limite=limitation,
            estado=PENDING,
        )
        results.append(result)
        if mode == "manual":
            return
        try:
            page = download(url).decode("utf-8")
            if mode == "historico":
                link = re.search(
                    r'href="(https://www\.inti\.gob\.ar/assets/[^"]*?cinemometros[^"]*?\.pdf)"', page, re.I
                )
                if not link:
                    raise ValueError("Cambió el listado histórico.")
                target, parse = link[1], historical_rows
            else:
                target, parse = sheet_url(page), sheet_rows
            content = download(target)
            result.update(recurso=target, sha256=hashlib.sha256(content).hexdigest())
            result.update(match_equipment(parse(content), parameters))
        except OSError:
            result.update(estado=NOT_AVAILABLE, accion="Reintentar desde la fuente oficial.")
        except (ValueError, csv.Error, RuntimeError):
            result.update(accion="Inspeccionar formato, columnas y alcance en la fuente.")

    consult("modelo", MODEL, "Verificar el acto de aprobación del modelo.", "manual")
    consult(
        "autorizacion",
        RADARS,
        "Solo rutas nacionales. Contrastar disposición, tramo y sentido.",
        "planilla" if query.get("ruta_nacional") is True else "manual",
    )
    try:
        portal = download(METROLOGY).decode("utf-8")
        links = set(
            re.findall(
                r'href="(?:https://www\.argentina\.gob\.ar)?(/[^"]*/cinemometros/verificaciones-(?:primitivas|periodicas-\d{4}))"',
                portal,
            )
        )
        if not links:
            raise ValueError("Cambió el portal.")
        for link in sorted(links):
            consult(
                link.split("/")[-1],
                urllib.parse.urljoin(METROLOGY, link),
                "El listado no sustituye el certificado individual.",
            )
    except (OSError, ValueError) as error:
        consult("verificaciones", METROLOGY, "Localizar manualmente los registros de cada año.", "manual")
        if isinstance(error, OSError):
            results[-1]["estado"] = NOT_AVAILABLE
    consult(
        "historico",
        INTI,
        "Fechas individuales. El PDF puede omitir filas partidas. Revisar la cabecera.",
        "historico",
    )
    return results
