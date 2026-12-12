"""Inventario reanudable por contenido y archivo de documentos con asociaciones confirmadas."""

import re
import shutil
import tempfile
from pathlib import Path

from .paths import MAX_RELATIVE_PATH_LENGTH, case_path_problems
from .constants import CASES
from .documents import inspect_document
from .locking import exclusive
from .storage import digest, inside, read_json, write_json

BATCH_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
SUPPORTED = {".pdf", ".jpg", ".jpeg", ".png"}


def index_path(workspace, name):
    if not BATCH_ID.fullmatch(name):
        raise ValueError("Usá un identificador de lote en minúsculas y con guiones.")
    return inside(workspace.private, f"lotes/{name}.json")


def survey(path, previous, allow_ocr):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Se requiere un archivo directo.")
    before = path.stat()
    checksum = digest(path)
    base = {"archivo": path.name, "sha256": checksum, "bytes": before.st_size}
    if (
        previous
        and previous.get("sha256") == checksum
        and previous.get("paginas")
        and (
            previous.get("destino")
            or not allow_ocr
            or all(page["metodo"] != "visual" for page in previous["paginas"])
        )
    ):
        return previous
    try:
        details = inspect_document(path, allow_ocr)
    except (ValueError, RuntimeError, OSError) as error:
        message = (
            str(error) if type(error) is ValueError else "No se pudo leer el documento. Comprobar integridad."
        )
        return {**base, "error": message}
    after = path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns) or digest(path) != checksum:
        raise ValueError("El archivo está cambiando. Esperar a que termine de copiarse.")
    return {**base, **details}


def summarize(entries):
    groups = {}
    pending = []
    for entry in entries:
        if entry.get("duplicado") or entry.get("error"):
            continue
        for page in entry["paginas"]:
            location = {"archivo": entry["archivo"], "pagina": page["pagina"]}
            if page["pendiente"] and not entry.get("destino"):
                pending.append({**location, "motivo": page["pendiente"]})
            assigned = {
                case.split("/")[-1]
                for case, numbers in entry.get("asociaciones", {}).items()
                if page["pagina"] in numbers
            }
            references = assigned or {item["valor"] for item in page["campos"].get("acta", [])}
            for identifier in sorted(references):
                group = groups.setdefault(identifier, {"paginas": [], "conflictos": [], "datos": {}})
                group["paginas"].append(location)
                ranges = group.setdefault("rangos", [])
                if (
                    ranges
                    and ranges[-1]["archivo"] == entry["archivo"]
                    and ranges[-1]["hasta"] + 1 == page["pagina"]
                ):
                    ranges[-1]["hasta"] = page["pagina"]
                else:
                    ranges.append(
                        {"archivo": entry["archivo"], "desde": page["pagina"], "hasta": page["pagina"]}
                    )
                if not assigned and page["pendiente"]:
                    group["cotejo_pendiente"] = True
                for field, values in page["campos"].items():
                    known = group["datos"].setdefault(field, [])
                    for item in values:
                        if item["valor"] not in known:
                            known.append(item["valor"])
                    if len(known) > 1 and field not in group["conflictos"]:
                        group["conflictos"].append(field)
    questions = {}
    for identifier, group in groups.items():
        unresolved = [key for key in ("titular", "juzgado") if not group["datos"].get(key)]
        group["faltantes"] = unresolved
        if all(
            any(entry.get("destino") and entry["archivo"] == location["archivo"] for entry in entries)
            for location in group["paginas"]
        ):
            group["accion"] = "archivado"
            continue
        issues = [*unresolved, *group["conflictos"]]
        if group.get("cotejo_pendiente"):
            issues.append("cotejo visual")
        group["accion"] = "resolver pendientes" if issues else "verificar asociación"
        if issues:
            people = group["datos"].get("titular", [])
            owner = people[0] if len(people) == 1 else "sin identificar"
            questions.setdefault(owner, {})[identifier] = issues
    duplicates = sum("duplicado" in item for item in entries)
    errors = sum("error" in item for item in entries)
    return {
        "archivos": len(entries),
        "actas": len(groups),
        "duplicados": duplicates,
        "errores": errors,
        "pendientes": pending,
        "grupos": groups,
        "consultas": questions,
        "documentos": entries,
    }


def inventory(workspace, name, paths=None, allow_ocr=True):
    """Vista previa privada sin traslados. Reutiliza páginas y confirmaciones por huella."""
    index = index_path(workspace, name)
    with exclusive(workspace.private / "escritura.lock"):
        saved = read_json(index, {"documentos": []})
        existing = {entry["archivo"]: entry for entry in saved["documentos"]}
        entries = []
        seen = {}
        for key, item in existing.items():
            if item.get("destino"):
                target = inside(workspace.root, item["destino"])
                if not target.is_file() or digest(target) != item["sha256"]:
                    item["error"] = "Falta la copia archivada o cambió su contenido. Revisar el original."
                else:
                    item.pop("error", None)
                    seen[item["sha256"]] = key
        for folder in workspace.folders():
            for archived in folder.iterdir():
                if archived.is_file() and not archived.is_symlink() and archived.suffix.lower() in SUPPORTED:
                    if archived.with_suffix(".md").exists():
                        continue
                    seen.setdefault(digest(archived), archived.relative_to(workspace.root).as_posix())
        if paths is None:
            paths = sorted(workspace.inbox.iterdir()) if workspace.inbox.exists() else []
        if len({path.name for path in paths}) != len(paths):
            raise ValueError("Usar lotes separados para documentos homónimos de distintas ubicaciones.")
        for path in paths:
            prior = existing.get(path.name)
            if (
                prior
                and prior.get("destino")
                and (path.is_symlink() or not path.is_file() or digest(path) != prior["sha256"])
            ):
                entries.append({**prior, "error": "El nombre ya tiene evidencia archivada. Usá otro lote."})
                continue
            try:
                entry = survey(path, existing.get(path.name), allow_ocr)
                checksum = entry["sha256"]
                # Un corte entre publicar la copia y actualizar el índice deja el
                # original todavía en entrada. Mantener sus páginas para reanudar.
                destination_seen = seen.get(checksum, "")
                resuming = bool(
                    prior
                    and prior.get("paginas")
                    and prior.get("sha256") == checksum
                    and destination_seen.startswith(CASES + "/")
                    and Path(destination_seen).name
                    in {path.name, f"entrada-{checksum[:8]}{path.suffix.lower()}"}
                )
                if checksum in seen and seen[checksum] != path.name and not resuming:
                    entry = {
                        "archivo": path.name,
                        "sha256": checksum,
                        "bytes": entry["bytes"],
                        "duplicado": seen[checksum],
                    }
                else:
                    seen[checksum] = path.name
            except (OSError, ValueError) as error:
                entry = {
                    "archivo": path.name,
                    "error": str(error) if isinstance(error, ValueError) else "No se pudo acceder al archivo.",
                }
            entries.append(entry)
            write_json(
                index,
                {
                    "documentos": entries
                    + [item for key, item in existing.items() if key not in {row["archivo"] for row in entries}]
                },
            )
        present = {item["archivo"] for item in entries}
        entries.extend(item for key, item in existing.items() if key not in present and item.get("destino"))
        result = summarize(entries)
        write_json(index, result)
        return result


def destination(workspace, case, filename, checksum):
    if Path(filename).suffix.lower() not in SUPPORTED:
        raise ValueError("Formato de original no admitido.")
    parts = case.split("/")
    if len(parts) != 3 or "por-identificar" in parts or "sin-titular" in parts:
        raise ValueError("Falta confirmar juzgado, titular o acta.")
    if any(
        folder.name == parts[2] and folder != inside(workspace.cases, case) for folder in workspace.folders()
    ):
        raise ValueError("El acta ya figura en otra carpeta. Resolver la discrepancia.")
    relative = f"{CASES}/{case}/{filename}"
    if case_path_problems(relative, workspace.root):
        raise ValueError("La carpeta del expediente o el nombre del archivo no es válido.")
    if len(relative) > MAX_RELATIVE_PATH_LENGTH:
        relative = f"{CASES}/{case}/entrada-{checksum[:8]}{Path(filename).suffix.lower()}"
    if len(relative) > MAX_RELATIVE_PATH_LENGTH:
        raise ValueError("Acortar la ruta de la carpeta antes de archivar.")
    return inside(workspace.root, relative)


def archive(workspace, name, filename, checksum, links, source=None, confirmations=None):
    """Una copia por original. Cada referencia confirmada enumera las páginas del caso."""
    index = index_path(workspace, name)
    with exclusive(workspace.private / "escritura.lock"):
        data = read_json(index)
        entry = next((row for row in data["documentos"] if row["archivo"] == filename), None)
        if not entry or not entry.get("paginas") or entry["sha256"] != checksum or not links:
            raise ValueError("Revisar inventario, huella y asociaciones antes de archivar.")
        pages = {page["pagina"] for page in entry["paginas"]}
        if set().union(*map(set, links.values())) != pages or not all(links.values()):
            raise ValueError("Falta confirmar el expediente de alguna página.")
        targets = [destination(workspace, case, filename, checksum) for case in links]
        for case, numbers in links.items():
            for page in entry["paginas"]:
                if page["pagina"] not in numbers or page["metodo"] != "texto":
                    continue
                references = {field["valor"] for field in page["campos"].get("acta", [])}
                if references and case.split("/")[-1] not in references:
                    raise ValueError("La página menciona otra acta. Revisar la asociación.")
        target = targets[0]
        if entry.get("destino"):
            saved = inside(workspace.root, entry["destino"])
            if entry["asociaciones"] == links and saved.is_file() and digest(saved) == checksum:
                return entry
            raise ValueError("El destino o la asociación cambió. Revisar la evidencia.")
        confirmations = confirmations or {}
        # Un documento aislado puede leerse bien y contradecir a otra hoja del mismo lote.
        groups = summarize(data["documentos"])["grupos"]
        for page in entry["paginas"]:
            conflicts = {
                field
                for case, numbers in links.items()
                if page["pagina"] in numbers
                for field in groups.get(case.split("/")[-1], {}).get("conflictos", [])
                if field in page["campos"]
            }
            if not page.get("pendiente") and not conflicts:
                continue
            confirmation = confirmations.get(str(page["pagina"]), {})
            if (
                confirmation.get("origen") not in {"usuario", "visual", "documento"}
                or not str(confirmation.get("motivo") or "").strip()
            ):
                raise ValueError(f"Registrar el cotejo de la página {page['pagina']} antes de asignarla.")
        original = source or inside(workspace.inbox, filename)
        if original.name != filename or original.is_symlink() or digest(original) != checksum:
            raise ValueError("Cambió el original. Volver a inventariar.")
        if target.exists() and digest(target) != checksum:
            raise ValueError("Ya existe un archivo diferente. Conservar ambos y resolver el nombre.")
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            with tempfile.TemporaryDirectory(dir=target.parent) as directory:
                staging = Path(directory) / "copia"
                shutil.copyfile(original, staging)
                if digest(staging) != checksum:
                    raise ValueError("Falló la verificación de copia. Se conservó la entrada.")
                target.hardlink_to(staging)
        if digest(target) != checksum:
            raise ValueError("La copia no coincide con el original.")
        entry.update(
            destino=target.relative_to(workspace.root).as_posix(),
            asociaciones=links,
            confirmaciones=confirmations,
        )
        write_json(index, summarize(data["documentos"]))
        if original.parent.resolve() == workspace.inbox and digest(original) == checksum:
            original.unlink()
        return entry
