"""La interfaz local reutiliza el listado, el registro de actuaciones y el control de entrega."""

import hashlib
from collections import Counter
from datetime import date
from pathlib import Path

from estado_casos import collect_cases, describe, load_business_day_counter
from verificar_escritos import check_descargo
from .constants import ANALYSIS, BRIEF, RESOURCES
from .events import add_event, history, revision
from .exports import export, bundle
from .local_http import Download
from .locking import exclusive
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


def case_id(relative):
    return hashlib.sha256(relative.encode()).hexdigest()[:24]


def summary(space, values, selected=None):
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
            id=case_id(relative),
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


class Panel:
    public = RESOURCES / "panel"
    assets = {"index.html", "panel.css", "panel.js"}

    def __init__(self, space):
        self.space = space

    def locate(self, identifier):
        for folder in self.space.folders():
            relative = folder.relative_to(self.space.cases).as_posix()
            if case_id(relative) == identifier:
                return relative, folder
        raise FileNotFoundError()

    def handle(self, method, route, values):
        if not self.space.cases.is_dir():
            raise ValueError("Datos inaccesibles. Reconectá la ubicación privada.")
        if method == "GET" and route in ("/casos", "/estadisticas"):
            rows = summary(self.space, values)
            if route == "/estadisticas":
                counts = {
                    key: dict(Counter(row[key] or "sin datos" for row in rows))
                    for key in ("juzgado", "cargo", "resultado")
                }
                counts["planteos"] = dict(
                    Counter(
                        point["id"] + " · " + point["resultado"] for row in rows for point in row["planteos"]
                    )
                )
                return {"total": len(rows), "conteos": counts}
            page = max(1, int(values.get("pagina", 1)))
            size = 25
            for row in rows:
                row.pop("planteos")
            return {
                "total": len(rows),
                "casos": rows[(page - 1) * size : page * size],
                "respaldos": read_json(self.space.private / "respaldos.json", {}),
            }
        if method == "POST" and route == "/respaldos":
            from .backups import backup, restore

            source = Path(values["archivo"])
            if not source.is_absolute():
                raise ValueError("Indicá la ruta completa del respaldo.")
            if values["operacion"] in {"respaldar", "cerrar-jornada"}:
                if values["clave"] != values.get("confirmacion"):
                    raise ValueError("Las contraseñas no coinciden.")
                if values["operacion"] == "cerrar-jornada":
                    from .retention import close_day

                    return close_day(self.space, source, values["clave"])
                return {"archivos": backup(self.space, source, values["clave"])}
            if values["operacion"] != "restaurar":
                raise ValueError("Seleccioná una operación de respaldo válida.")
            destination = Path(values["destino"])
            if not destination.is_absolute() or destination.resolve().is_relative_to(self.space.root):
                raise ValueError("Elegí una carpeta nueva fuera de los datos activos.")
            return {"archivos": restore(source, destination, values["clave"])}
        if method == "POST" and route == "/entrada":
            from .batches import inventory

            result = inventory(self.space, "panel")
            return {key: result[key] for key in ("archivos", "duplicados", "actas", "errores", "pendientes")}
        parts = route.strip("/").split("/")
        if parts[0] != "casos" or len(parts) not in (2, 3):
            raise FileNotFoundError()
        relative, folder = self.locate(parts[1])
        action = parts[2] if len(parts) == 3 else ""
        brief, analysis = inside(folder, BRIEF), inside(folder, ANALYSIS)
        if method == "GET" and not action:
            problems, warnings = check_descargo(brief, delivery=True)
            review = {}
            if analysis.is_file():
                try:
                    review = record(analysis.read_text(encoding="utf-8"))
                except ValueError:
                    warnings.append("Falta completar la revisión estructurada.")
            [row] = summary(self.space, {}, selected=relative)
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
                escrito=brief.read_text(encoding="utf-8") if brief.is_file() else "",
                analisis=content,
            )
        if method == "GET" and action == "archivo":
            path = inside(folder, values["nombre"])
            if path.parent != folder or not visible_document(path):
                raise FileNotFoundError()
            return Download(path.name, path.read_bytes())
        if method != "POST":
            raise FileNotFoundError()
        if action == "actuaciones":
            return add_event(self.space, relative, values["evento"], values["version"])
        with exclusive(self.space.private / "escritura.lock"):
            if revision(folder) != values["version"]:
                raise ValueError("El expediente cambió. Recargá el detalle.")
            if action == "exportaciones":
                return export(
                    folder, values["formato"], values.get("fuente", BRIEF), values.get("borrador") is True
                )
            if action == "paquete":
                return {
                    "seleccion": bundle(
                        folder, values["archivo"], values["adjuntos"], values.get("confirmado") is not True
                    )
                }
            if action == "revision":
                problems, notices = check_descargo(brief, delivery=True)
                return {"problemas": problems, "avisos": notices}
        raise FileNotFoundError()
