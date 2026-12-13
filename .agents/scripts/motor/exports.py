"""Exportación voluntaria de un caso. Preparar y validar los derivados antes de publicarlos."""

import importlib.util
import re
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pymupdf
from lxml import etree, html

from .constants import ANALYSIS, BRIEF, CASES, CONTROL_FILE, RESOURCES
from .paths import MAX_RELATIVE_PATH_LENGTH
from .review import control, record
from .storage import digest, inside, read_json, write_json

EXPORT_VERSION = 3
PDF_SCRIPT = RESOURCES / "skills/generar-pdf/scripts/md_to_pdf.py"
FORMATS = {"pdf", "docx"}
ATTACHMENTS = {".pdf", ".png", ".jpg", ".jpeg"}
DRAFT = "BORRADOR · PENDIENTE DE REVISIÓN · NO PRESENTAR"
TEXT_BLOCKS = {"p", "li", "h1", "h2", "h3", "td", "th"}
SALUTATION = "Saludo a Ud."


def pdf_engine():
    spec = importlib.util.spec_from_file_location("md_to_pdf", PDF_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def clean(text):
    return re.sub(r"[\W_]+", "", text, flags=re.UNICODE).casefold()


def text_blocks(root):
    """Conserva unido el texto en línea y separa cada sublista en su posición de lectura."""
    depth = 0
    fragments = []
    for event, element in etree.iterwalk(root, events=("start", "end", "comment", "pi")):
        if element.tag in TEXT_BLOCKS:
            if fragments:
                yield "".join(fragments)
                fragments.clear()
            depth += 1 if event == "start" else -1
        text = element.text if event == "start" else element.tail
        if depth and text:
            fragments.append(text)


def closing_blocks(root):
    """Párrafos de cierre: los que siguen al último pedido del petitorio, cualquiera sea la jurisdicción.

    En la Provincia son «A la espera de una resolución favorable…» y el saludo; en la Ciudad, solo el
    saludo. Sin lista de pedidos, el último párrafo del documento.
    """
    items = root.xpath("(//li)[last()]")
    paragraphs = items[0].xpath("following::p") if items else root.xpath("(//p)[last()]")
    return [paragraph.text_content() for paragraph in paragraphs if paragraph.text_content().strip()]


def validate(path, root):
    expected = {item.get("href") for item in root.iter("a")}
    if path.suffix == ".pdf":
        with pymupdf.open(path) as document:
            pages = [page.get_text() for page in document]
            if not pages or not all(page.strip() for page in pages):
                raise ValueError("Hay una página en blanco. Corregir la maquetación.")
            links = {link["uri"] for page in document for link in page.get_links() if link.get("uri")}
            actual = "\n".join(pages)
            last_page = clean(pages[-1])
            closing = closing_blocks(root)
            # Solo los escritos cierran con el saludo: un análisis no tiene cierre que mantener unido.
            if any(SALUTATION in block for block in closing) and any(clean(block) not in last_page for block in closing):
                raise ValueError("El cierre quedó dividido. Ajustar la última página.")
            for page in pages[:-1]:
                if any(
                    clean(page).endswith(clean(item.text_content())) for item in root.xpath(".//h1|.//h2|.//h3")
                ):
                    raise ValueError("Hay un título al final de una página. Ajustar el salto.")
    else:
        with ZipFile(path) as archive:
            xml = etree.fromstring(archive.read("word/document.xml"))
            relations = etree.fromstring(archive.read("word/_rels/document.xml.rels"))
            links = {link.get("Target") for link in relations if link.get("TargetMode") == "External"}
            actual = "".join(xml.xpath('//*[local-name()="t"]/text()'))
    if expected != links:
        raise ValueError("Los destinos de los enlaces no coinciden con el Markdown.")
    normalized = clean(actual)
    offset = 0
    for block in text_blocks(root):
        value = clean(block)
        if not value:
            continue
        match = normalized.find(value, offset)
        if match < 0:
            raise ValueError("Falta texto o cambió su orden. Revisar el derivado antes de entregar.")
        offset = match + len(value)
    return len(links)


def unique_path(folder, stem, suffix):
    for number in range(1, 10000):
        name = f"{stem}{'-' + str(number) if number > 1 else ''}.{suffix}"
        target = inside(folder, name)
        if not target.exists():
            if len("/".join(target.parts[-5:])) > MAX_RELATIVE_PATH_LENGTH:
                raise ValueError("El nombre de la exportación excede el máximo de ruta.")
            return target
    raise ValueError("Demasiadas versiones de este documento.")


def export(folder, format_name, source=BRIEF, allow_draft=False):
    """El llamador mantiene el bloqueo de escritura y la autorización para el formato."""
    from verificar_escritos import check_descargo

    if format_name not in FORMATS or source not in (BRIEF, ANALYSIS):
        raise ValueError("Seleccioná PDF o DOCX y un documento del expediente.")
    path = inside(folder, source)
    if not path.is_file():
        raise ValueError("Falta el Markdown seleccionado.")
    checksum = digest(path)
    issues = check_descargo(path, delivery=True)[0] if source == BRIEF else []
    if issues and not allow_draft:
        raise ValueError("Hay pendientes de revisión. Solo puede generarse un borrador identificado.")
    markdown = path.read_text(encoding="utf-8")
    if issues:
        markdown = f"# {DRAFT}\n\n" + markdown
    engine = pdf_engine()
    rendered = engine.render_html(markdown)
    root = html.fragment_fromstring(rendered, create_parent="main")
    if root.xpath(".//img|.//object|.//script|.//iframe|.//style|.//link"):
        raise ValueError("Revisar contenido externo del Markdown.")
    state = control(folder)
    artifacts = state.setdefault("exportaciones", {})
    stem = "borrador" if issues else path.stem
    for name, saved in artifacts.items():
        if (
            saved.get("fuente") == source
            and saved["huella"] == checksum
            and saved["motor"] == EXPORT_VERSION
            and saved["borrador"] == bool(issues)
            and name.endswith("." + format_name)
        ):
            existing = inside(folder, name)
            if existing.is_file() and digest(existing) == saved["archivo"]:
                return {"archivo": name, "pendientes": issues, "enlaces": validate(existing, root)}
    target = unique_path(folder, stem, format_name)
    with tempfile.TemporaryDirectory(dir=folder) as staging:
        output = Path(staging) / target.name
        if format_name == "pdf":
            engine.render_pdf(rendered, output)
        else:
            from .word import render_word

            render_word(root, output)
        links = validate(output, root)
        if checksum != digest(path):
            raise ValueError("El escrito cambió durante la exportación.")
        target.hardlink_to(output)
    artifacts[target.name] = dict(
        fuente=source, huella=checksum, archivo=digest(target), motor=EXPORT_VERSION, borrador=bool(issues)
    )
    write_json(inside(folder, CONTROL_FILE), state)
    return {"archivo": target.name, "pendientes": issues, "enlaces": links}


def bundle(folder, name, selected, preview=True):
    """Solo un escrito vigente y adjuntos confirmados para este único presentante."""
    from verificar_escritos import check_descargo

    saved = control(folder).get("exportaciones", {}).get(name)
    path = inside(folder, name)
    if (
        not saved
        or saved["fuente"] != BRIEF
        or saved["borrador"]
        or path.parent != folder.resolve()
        or saved["archivo"] != digest(path)
        or saved["huella"] != digest(folder / BRIEF)
        or check_descargo(folder / BRIEF, delivery=True)[0]
    ):
        raise ValueError("Elegí un escrito revisado y actualizado.")
    review = record((folder / ANALYSIS).read_text(encoding="utf-8"))
    allowed = review.get("adjuntos_individuales", [])
    shared = set(review.get("paginas_compartidas", {}))
    if folder.parents[2].name == CASES:
        from .storage import Workspace

        space = Workspace(folder.parents[3])
        for index in (space.private / "lotes").glob("*.json"):
            for item in read_json(index).get("documentos", []):
                if item.get("destino") and len(item.get("asociaciones", {})) > 1:
                    if inside(space.root, item["destino"]).parent == folder.resolve():
                        shared.add(Path(item["destino"]).name)
    if not selected or len(set(selected)) != len(selected):
        raise ValueError("Elegí adjuntos individuales sin repeticiones.")
    files = [path]
    for filename in selected:
        document = inside(folder, filename)
        if (
            filename not in allowed
            or filename in shared
            or document.parent != path.parent
            or document.suffix.lower() not in ATTACHMENTS
            or filename not in review["documentos"]
            or filename in control(folder)["exportaciones"]
            or digest(document) != review["documentos"][filename]
        ):
            raise ValueError("Adjunto fuera de la selección individual verificada.")
        files.append(document)
    names = [item.name for item in files]
    if preview:
        return names
    target = unique_path(folder, "presentacion", "zip")
    with tempfile.TemporaryDirectory(dir=folder) as directory:
        archive_path = Path(directory) / target.name
        with ZipFile(archive_path, "w", compression=ZIP_DEFLATED) as archive:
            for item in files:
                archive.write(item, item.name)
        with ZipFile(archive_path) as archive:
            if archive.namelist() != names or archive.testzip():
                raise ValueError("El paquete no coincide con la selección.")
        target.hardlink_to(archive_path)
    return target.name
