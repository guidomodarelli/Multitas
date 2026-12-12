"""El catálogo es el mismo para el análisis documental y para la tienda."""

import re
from dataclasses import dataclass

from .constants import DOCUMENT_ONLY, ENGINE_VERSION, PROCEDURE, RESOURCES, SCHEMA
from .storage import inside, read_json

RESOURCE_KEYS = {"fuentes", "plazos", "calendarios", "argumentos", "plantilla", "reglas", "casos"}
VALIDATION = {"compatible", "validado", "parcial", "pendiente", "suspendido"}
IDENTIFIER = re.compile(r"ar-[a-z0-9]+(?:-[a-z0-9]+)*")


@dataclass(frozen=True)
class Decision:
    status: str
    reason: str
    module: str = ""
    version: str = ""
    available: bool = False
    sale: bool = False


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
        if not RESOURCE_KEYS <= files.keys() or not all(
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
        modules[identifier] = document
    return modules


def coverage(modules, territory, authority, charge, municipality="", procedure=PROCEDURE):
    """Resolver la combinación exacta. Una instalación compatible no autoriza la venta."""
    module = modules.get(territory)
    if not module:
        return Decision("pendiente", "Sin módulo validado para este territorio.")
    status = module["estado"]
    if status in {"suspendido", "pendiente"}:
        return Decision(status, "Solo se puede analizar la documentación.")
    matches = [
        scope
        for scope in module["alcances"]
        if scope["autoridad"] == authority
        and charge in scope["conductas"]
        and scope["procedimiento"] == procedure
        and scope.get("municipio", municipality) == municipality
    ]
    if len(matches) != 1 or status == "parcial" or matches[0].get("estado", status) != status:
        return Decision("parcial", "Falta validar esta combinación de autoridad, trámite y conducta.")
    return Decision(status, "Alcance identificado.", territory, module["version"], True, status == "validado")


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
        )
        if not result.available:
            return result
    return result
