"""Catálogo de alcance documental y territorial de cada procedimiento."""

import re
from dataclasses import dataclass

from . import municipios
from urllib.parse import urlsplit

from .constants import DOCUMENT_ONLY, ENGINE_VERSION, PROCEDURE, RESOURCES, SCHEMA
from .constants import CONTRACT_KEYS as CONTRACT_KEYS_FOR_DOMAINS
from .dominios import for_territory
from .storage import inside, read_json

RESOURCE_KEYS = {"fuentes", "plazos", "calendarios", "argumentos", "plantilla", "reglas", "casos"}
# Recursos opcionales: registro de partidos y de órganos de juzgamiento con su estado de verificación.
OPTIONAL_RESOURCES = {"partidos", "organos"}
VALIDATION = {"compatible", "validado", "parcial", "pendiente", "suspendido"}
# Estados de la matriz de trabajo y su equivalente en el catálogo (ver docs/modulos.md).
MATRIX_STATES = {
    "validada": "validado",
    "en-prueba": "parcial",
    "pendiente": "pendiente",
    "suspendida": "suspendido",
    "fuera-de-alcance": "pendiente",
}
ACCREDITED = "acreditado"
IDENTIFIER = re.compile(r"ar-[a-z0-9]+(?:-[a-z0-9]+)*")


@dataclass(frozen=True)
class Decision:
    status: str
    reason: str
    module: str = ""
    version: str = ""
    available: bool = False
    partido: str = ""
    organo: str = ""


def catalog(resources=RESOURCES):
    modules = {}
    for path in sorted((resources / "territorios").glob("*/modulo.json")):
        document = read_json(inside(resources, path.relative_to(resources).as_posix()))
        identifier = document.get("id", "")
        if not IDENTIFIER.fullmatch(identifier) or identifier in modules or path.parent.name != identifier:
            raise ValueError("Identificador territorial inválido, repetido o distinto de la carpeta.")
        if document.get("motor") != ENGINE_VERSION or document.get("esquema") != SCHEMA:
            raise ValueError(f"Módulo incompatible con el motor actual ({identifier}).")
        if (
            document.get("estado") not in VALIDATION
            or document.get("pais") != "AR"
            or not document.get("nombre")
        ):
            raise ValueError(f"Validación territorial incompleta ({identifier}).")
        if not re.fullmatch(r"\d+\.\d+\.\d+", document.get("version", "")):
            raise ValueError(f"Versión territorial inválida ({identifier}).")
        files = document.get("recursos", {})
        if not RESOURCE_KEYS <= files.keys() or not files.keys() <= RESOURCE_KEYS | OPTIONAL_RESOURCES or not all(
            inside(resources, name).is_file() for name in files.values()
        ):
            raise ValueError(f"Faltan recursos para {identifier}.")
        if not document.get("alcances") or not document.get("referencias"):
            raise ValueError(f"Faltan alcances o referencias de {identifier}.")
        for reference in document["referencias"]:
            if reference.get("ambito") not in {"nacional", "local"} or not reference.get("criterio"):
                raise ValueError("Cada fuente necesita ámbito y criterio de aplicación.")
        combinations = set()
        for scope in document["alcances"]:
            if not all(scope.get(key) for key in ("autoridad", "procedimiento", "conductas")):
                raise ValueError(f"Alcance incompleto en {identifier}.")
            for charge in scope["conductas"]:
                key = (scope["autoridad"], scope["procedimiento"], scope.get("municipio"), charge)
                if key in combinations:
                    raise ValueError(f"Alcance repetido en {identifier}.")
                combinations.add(key)
        for key in OPTIONAL_RESOURCES & files.keys():
            document["_" + key] = read_json(inside(resources, files[key]))
        if "partidos" in files:
            municipios.validate(document["_partidos"])
        modules[identifier] = document
    return modules


def _organ(module, authority, partido, sede):
    """Buscar el órgano acreditado: por partido para faltas o por sede para los circuitos provinciales."""
    organs = module.get("_organos", {}).get("organos", [])
    if partido:
        found = [item for item in organs if item["autoridad"] == authority and item.get("partido") == partido]
    else:
        found = [item for item in organs if item["autoridad"] == authority and item["id"] == sede]
    return found[0] if len(found) == 1 else None


def coverage(modules, territory, authority, charge, municipality="", procedure=PROCEDURE, sede=""):
    """Resolver la combinación exacta en tres niveles: partido reconocido, órgano acreditado y trámite habilitado.

    Una cobertura parcial, un lugar desconocido o ambiguo y un órgano sin acreditar permiten
    únicamente análisis documental.
    """
    module = modules.get(territory)
    if not module:
        return Decision("pendiente", "Sin módulo validado para este territorio.")
    status = module["estado"]
    if status in {"suspendido", "pendiente"}:
        return Decision(status, "Solo se puede analizar la documentación.", territory, module["version"])
    matches = [
        scope
        for scope in module["alcances"]
        if scope["autoridad"] == authority
        and charge in scope["conductas"]
        and scope["procedimiento"] == procedure
        and scope.get("municipio", municipality) == municipality
    ]
    if len(matches) != 1 or status == "parcial" or matches[0].get("estado", status) != status:
        detail = matches[0].get("motivo", "") if len(matches) == 1 else ""
        return Decision("parcial", f"Falta validar esta combinación de autoridad, trámite y conducta. {detail}".strip())
    scope, partido = matches[0], ""
    if "_partidos" in module and (municipality or scope.get("requiere_partido")):
        place = municipios.resolve(module["_partidos"], municipality)
        if place.kind in {municipios.UNKNOWN, municipios.AMBIGUOUS}:
            names = f" ({', '.join(place.names)})" if place.names else ""
            return Decision(DOCUMENT_ONLY, f"Partido no identificado: {place.reason}{names}", territory, module["version"])
        partido = place.partido
    if "_organos" in module:
        organ = _organ(module, authority, partido if scope.get("requiere_partido") else "", sede)
        if not organ or organ.get("estado") != ACCREDITED:
            detail = organ.get("motivo", "") if organ else "No figura en el registro de órganos."
            return Decision(
                DOCUMENT_ONLY,
                f"Órgano de juzgamiento sin acreditar en fuente oficial. {detail}".strip(),
                territory,
                module["version"],
                partido=partido,
            )
        if charge in organ.get("suspendidas", {}):
            return Decision(
                "suspendido",
                f"Combinación suspendida: {organ['suspendidas'][charge]}",
                territory,
                module["version"],
                partido=partido,
                organo=organ["id"],
            )
        return Decision(status, "Alcance identificado.", territory, module["version"], True, partido, organ["id"])
    return Decision(status, "Alcance identificado.", territory, module["version"], True, partido)


# Señales del órgano y del procedimiento que identifican la jurisdicción. Nunca se leen del domicilio
# del titular, de la chapa ni del lugar de la infracción.
JURISDICTION_SIGNALS = {
    "ar-c": (
        "ciudad autonoma", "caba", "c.a.b.a", "controlador administrativo", "control de faltas", "uacf",
        "ley 1217", "ley 451", "gcba", "penal, contravencional y de faltas",
    ),
    "ar-b": (
        "provincia de buenos aires", "ley 13.927", "ley 13927", "decreto 532", "juzgado administrativo de infracciones",
        "juzgado de faltas", "tribunal de faltas", "infraccionesba", "8751",
    ),
}
ORGAN_FIELDS = ("emisor", "juzgado", "evidencia_competencia")
# Anotación del lugar físico de una sede ("Juzgado Provincial Lomas de Zamora (asiento CABA)"). Indica
# dónde atiende el órgano, no a qué jurisdicción pertenece, así que no cuenta como señal territorial.
SEAT_ANNOTATION = re.compile(
    r"\(?\b(?:con\s+)?(?:asiento|sede)\s+(?:en\s+)?(?:la\s+)?"
    r"(?:caba|c\.a\.b\.a\.?|ciudad autonoma de buenos aires|ciudad de buenos aires)\)?"
)


def jurisdiction(fields):
    """Territorio que indican el emisor, el órgano y la evidencia de competencia.

    Devuelve (territorio, motivo). Con señales de ambas jurisdicciones o de ninguna, el territorio
    queda vacío y el motivo explica qué aclarar. El domicilio del titular no se considera.
    """
    text = " ".join(str(fields.get(key) or "") for key in ORGAN_FIELDS).lower()
    text = text.replace("á", "a").replace("ó", "o").replace("í", "i").replace("é", "e").replace("ú", "u")
    text = SEAT_ANNOTATION.sub(" ", text)
    found = {territory for territory, signals in JURISDICTION_SIGNALS.items() if any(signal in text for signal in signals)}
    if len(found) == 1:
        return found.pop(), "Jurisdicción identificada por el órgano documentado."
    if found:
        return "", "El órgano documentado menciona la Ciudad y la Provincia. Pedir la constancia que aclare la radicación."
    return "", "La documentación no identifica si el órgano es de la Ciudad o de la Provincia. Pedir la notificación con el órgano de juzgamiento."


def select(modules, fields):
    """Exigir evidencia de competencia, sin inferirla de domicilio, chapa, ubicación o carpeta."""
    required = (
        "territorio",
        "autoridad",
        "emisor",
        "juzgado",
        "tipo_infraccion",
        "documento_competencia",
        "pagina_competencia",
        "evidencia_competencia",
    )
    missing = [field for field in required if not fields.get(field)]
    if fields.get("autoridad") == "faltas" and not fields.get("municipio"):
        missing.append("municipio")
    if missing:
        return Decision(DOCUMENT_ONLY, "Aclarar en conjunto " + ", ".join(missing) + ".")
    if not re.fullmatch(r"[1-9]\d*", str(fields["pagina_competencia"])):
        return Decision(DOCUMENT_ONLY, "Identificar la página de la autoridad.")
    detected, reason = jurisdiction(fields)
    if fields["territorio"] in JURISDICTION_SIGNALS and detected != fields["territorio"]:
        if detected:
            reason = f"El órgano documentado corresponde a {modules.get(detected, {}).get('nombre', detected)}, no al territorio elegido."
        return Decision(DOCUMENT_ONLY, reason)
    documented = {fields.get(key) for key in ("autoridad_acta", "autoridad_notificacion")} - {None, ""}
    if len(documented) > 1:
        return Decision(DOCUMENT_ONLY, "El acta y la notificación indican autoridades distintas. Pedir la constancia que aclare la radicación.")
    known = {scope["autoridad"] for module in modules.values() for scope in module.get("alcances", [])}
    if documented & known and fields["autoridad"] not in documented:
        return Decision(DOCUMENT_ONLY, "La autoridad elegida no coincide con la que indican el acta y la notificación. Corregir el tipo de autoridad.")
    if fields.get("conflicto_competencia") or fields.get("conflicto_normativo"):
        return Decision(DOCUMENT_ONLY, "Resolver la contradicción documentada antes de continuar.")
    for charge in fields["tipo_infraccion"].split(","):
        result = coverage(
            modules,
            fields["territorio"],
            fields["autoridad"],
            charge.strip(),
            fields.get("municipio"),
            fields.get("procedimiento") or PROCEDURE,
            fields.get("sede") or "",
        )
        if not result.available:
            return result
    return result


# Sitios municipales admitidos para citar normas locales: solo dominios estatales argentinos.
MUNICIPAL_HOST = re.compile(r"^[a-z0-9.-]+\.(?:gob|gov)\.ar$")


def case_domains(modules, fields):
    """Dominios oficiales para las citas de un caso: los de su jurisdicción y, si el caso quedó habilitado
    para un órgano municipal acreditado, los del sitio oficial que acreditó ese órgano (ordenanzas locales)."""
    domains = list(for_territory(fields.get("territorio")))
    if not (CONTRACT_KEYS_FOR_DOMAINS & fields.keys()):
        return tuple(domains)
    decision = select(modules, fields)
    module = modules.get(decision.module, {})
    if not decision.available or not decision.partido:
        return tuple(domains)
    for organ in module.get("_organos", {}).get("organos", []):
        if organ.get("partido") != decision.partido or organ.get("estado") != ACCREDITED:
            continue
        for source in organ.get("fuentes", []):
            host = urlsplit(source.get("url", "")).hostname or ""
            if MUNICIPAL_HOST.match(host) and host not in domains:
                domains.append(host)
    return tuple(domains)
