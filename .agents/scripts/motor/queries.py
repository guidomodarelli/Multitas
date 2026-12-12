"""Consultas privadas para el agente. No inicia servidores ni modifica expedientes."""

from collections import Counter
from datetime import date

from estado_casos import collect_cases, describe, load_business_day_counter
from verificar_escritos import check_descargo
from .constants import ANALYSIS, BRIEF, BACKUP_STATUS
from .events import history, revision
from .review import control, current_approval, record
from .storage import digest, inside, read_json


DOCUMENT_FORMATS = {".pdf", ".doc", ".docx", ".png", ".jpg", ".jpeg", ".md", ".zip"}


def visible_document(path):
    return (
        path.suffix.lower() in DOCUMENT_FORMATS
        and not path.name.startswith((".", "~"))
        and not path.is_symlink()
        and path.is_file()
    )


def summary(space, values, selected=None):
    if not space.cases.is_dir():
        raise ValueError("Datos inaccesibles. Reconectá la ubicación privada.")
    today = date.today()
    threshold = int(values.get("umbral", 5))
    if threshold not in (1, 3, 5, 10, 15):
        raise ValueError("Revisá el umbral de alertas.")
    counter, missing = load_business_day_counter()
    rows = []
    for case in collect_cases(True, space.cases, selected=selected):
        relative = case["relative"]
        folder = inside(space.cases, relative)
        court, person, number = relative.split("/")
        fields = case["fields"]
        when = fields.get("fecha_hecho") or ""
        order, description, alert = describe(case, today, counter, threshold, missing)
        events = history(folder)
        result = next((item for item in reversed(events) if item["tipo"] == "resolucion"), {})
        row = dict(
            caso=relative,
            juzgado=court,
            persona=person,
            acta=number,
            alerta=alert,
            etapa=case["stage"] or "",
            estado=case["state"],
            fecha=when,
            accion=description.split(" · ", 2)[-1],
            cargo=fields.get("tipo_infraccion") or "",
            resultado=result.get("resultado", "pendiente"),
            orden=order.isoformat(),
            pendientes="sí"
            if (case["stage"] == "pendiente-documentacion" or not case["notification"])
            else "no",
            planteos=result.get("planteos", []),
        )
        if any(
            values.get(key) and values[key].casefold() not in row[key].casefold()
            for key in ("persona", "juzgado", "acta", "cargo", "estado", "pendientes", "resultado")
        ):
            continue
        if values.get("estado") and values["estado"] != row["estado"]:
            continue
        if values.get("resultado") and values["resultado"] != row["resultado"]:
            continue
        if values.get("alertas") and not alert:
            continue
        if (
            values.get("desde")
            and when < values["desde"]
            or values.get("hasta")
            and (not when or when > values["hasta"])
        ):
            continue
        if values.get("buscar") and values["buscar"].casefold() not in relative.casefold():
            continue
        rows.append(row)
    return sorted(rows, key=lambda item: (not item["alerta"], item["orden"], item["acta"]))


PAGE_SIZE = 25


def list_cases(space, filters):
    """Devolver solo las filas solicitadas con su ruta relativa para la próxima consulta."""
    rows = summary(space, filters)
    page = int(filters.get("pagina", 1))
    if page < 1:
        raise ValueError("La página debe ser positiva.")
    start = (page - 1) * PAGE_SIZE
    selected = rows[start:start + PAGE_SIZE]
    for row in selected:
        row.pop("planteos")
    return {
        "total": len(rows),
        "casos": selected,
        "pagina_siguiente": page + 1 if start + PAGE_SIZE < len(rows) else None,
        "respaldos": read_json(inside(space.private, BACKUP_STATUS), {}),
    }


def statistics(space, filters):
    """Contar la última resolución de cada expediente sin duplicar actuaciones."""
    rows = summary(space, filters)
    counts = {
        key: dict(Counter(row[key] or "sin datos" for row in rows))
        for key in ("juzgado", "cargo", "resultado")
    }
    counts["planteos"] = dict(Counter(
        point["id"] + " · " + point["resultado"] for row in rows for point in row["planteos"]
    ))
    return {"total": len(rows), "conteos": counts}


def detail(space, relative):
    """Separar metadatos y controles del texto privado, que solo se lee cuando hace falta."""
    folder = inside(space.cases, relative)
    if len(relative.split("/")) != 3 or not folder.is_dir():
        raise ValueError("Elegí una carpeta de acta existente.")
    brief, analysis = inside(folder, BRIEF), inside(folder, ANALYSIS)
    problems, warnings = check_descargo(brief, delivery=True)
    review = {}
    if analysis.is_file():
        try:
            review = record(analysis.read_text(encoding="utf-8"))
        except ValueError:
            warnings.append("Falta completar la revisión estructurada.")
    [row] = summary(space, {}, selected=relative)
    content = analysis.read_text(encoding="utf-8") if analysis.is_file() else ""
    date_sources = []
    for line in content.splitlines():
        if line.strip().startswith("|"):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if len(cells) >= 3 and cells[0].strip("`").startswith(("fecha_", "vencimiento_")):
                date_sources.append(" · ".join(cells[:3]))
    return dict(
        version=revision(folder),
        huella=digest(brief) if brief.is_file() else None,
        accion=row["accion"],
        fechas=date_sources,
        estado=row["estado"],
        problemas=problems,
        avisos=warnings,
        aprobado=current_approval(folder),
        actuaciones=history(folder),
        archivos=[item.name for item in sorted(folder.iterdir()) if visible_document(item)],
        adjuntos=review.get("adjuntos_individuales", []),
        exportaciones=list(control(folder).get("exportaciones", {})),
        etapa=row["etapa"],
    )
