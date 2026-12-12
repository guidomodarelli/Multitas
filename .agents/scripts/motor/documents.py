"""Clasificación local. Las lecturas son propuestas para cotejar con la página visible."""

import io
import os
import re
import shutil
import subprocess

import pymupdf

from .constants import PROGRAM

MAX_BYTES = 64 * 1024 * 1024
MAX_PAGES = 200
MAX_PIXELS = 24_000_000
OCR_TIMEOUT = 20
OCR_DPI = 210
MAX_SKEW_DEGREES = 6
SAMPLE_WIDTH = 550
MIN_SKEW_GAIN = 1.12
TESSDATA = PROGRAM / ".venv" / "tessdata"
FORMATS = {b"%PDF-": "pdf", b"\x89PNG\r\n\x1a\n": "png", b"\xff\xd8\xff": "jpeg"}
DOCUMENT_TYPES = (
    ("resolucion", r"\bresuelvo\b|resoluci[oó]n\s+n"),
    ("acuse", r"aviso de retorno|acuse de recibo"),
    ("sobre", r"matasellos|remitente:"),
    ("notificacion", r"notificaci[oó]n|se (?:le )?notifica"),
    ("comprobante", r"comprobante|constancia de presentaci[oó]n"),
    ("cedula", r"c[eé]dula de identificaci[oó]n"),
    ("dni", r"documento nacional de identidad"),
    ("acta", r"acta (?:de )?infracci[oó]n|acta\s*(?:n[°ºo.]?|:)"),
)
ACT_PATTERN = r"\b\d{2,3}-\d{2,3}-\d{5,}-\d\b"
# El aviso puede continuar con otros campos en el mismo renglón. El separador
# solo termina el nombre ante otra etiqueta, para preservar iniciales y apellidos.
HOLDER_PATTERN = (
    r"\b(?:titular|infractor)[ \t]*:[ \t]*([^\r\n|]{2,90}?)"
    r"(?=[\r\n|]|$|[.,;]?[ \t]+(?:d\.?n\.?i\.?|cuit|cuil|dominio|patente|domicilio|titular|infractor)[ \t]*:)"
)
FIELD_PATTERNS = {
    "acta": ACT_PATTERN,
    "dominio": r"(?:dominio|patente)\s*:?\s*([a-z]{2}\s?\d{3}\s?[a-z]{2}|[a-z]{3}\s?\d{3})\b",
    "titular": HOLDER_PATTERN,
    "juzgado": r"(juzgado[^\n|]{2,160})",
    "fecha_hecho": r"fecha (?:del )?hecho\s*:?\s*(\d{1,2}/\d{1,2}/\d{4})",
    "fecha_notificacion": r"fecha de recepci[oó]n\s*:?\s*(\d{1,2}/\d{1,2}/\d{4})",
    "serie": r"serie\s*:\s*([^\n|]{1,40})",
    "modelo": r"modelo\s*:\s*([^\n|]{1,60})",
    "marca": r"marca\s*:\s*([^\n|]{1,60})",
    "tipo_infraccion": r"(?:infracci[oó]n|conducta)[ \t]*:[ \t]*([^\n|]{2,100})",
    "lugar": r"(?:lugar|ubicaci[oó]n)[ \t]*:[ \t]*([^\n|]{2,120})",
}


def fields_for(text, page=None):
    fields = {}
    for name, pattern in FIELD_PATTERNS.items():
        found = []
        for match in re.finditer(pattern, text, re.I):
            literal = (match.group(1) if match.groups() else match.group()).strip()
            normalized = " ".join(literal.upper().split())
            if name == "dominio":
                normalized = normalized.replace(" ", "")
            regions = page.search_for(literal) if page is not None and len(found) < 10 else []
            found.append(
                {"literal": literal, "valor": normalized, "region": list(regions[0]) if regions else None}
            )
        if found:
            fields[name] = found
    return fields


def deskew_angle(image):
    """Estimar la inclinación por concentración horizontal de tinta, sin tocar la imagen original."""
    from PIL import Image

    sample = image.copy()
    sample.thumbnail((SAMPLE_WIDTH, SAMPLE_WIDTH))

    def alignment(angle):
        rotated = sample.rotate(angle, expand=True, fillcolor=255)
        profile = rotated.resize((1, rotated.height), Image.Resampling.BOX).tobytes()
        return sum((value - previous) ** 2 for value, previous in zip(profile[1:], profile))

    straight = alignment(0)
    score, angle = max((alignment(angle), angle) for angle in range(-MAX_SKEW_DEGREES, MAX_SKEW_DEGREES + 1))
    return angle if score > straight * MIN_SKEW_GAIN else 0


def recognize(page):
    """Probar orientaciones de una copia en memoria. Nunca aceptar OCR sin cotejo visual."""
    from PIL import Image, ImageOps

    executable = shutil.which("tesseract")
    if not executable:
        raise ValueError("Falta Tesseract. Revisar la página visualmente o activar OCR.")
    scale = min(OCR_DPI / 72, (MAX_PIXELS / max(1, page.rect.get_area())) ** 0.5)
    pixmap = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), colorspace=pymupdf.csGRAY)
    image = ImageOps.autocontrast(Image.frombytes("L", (pixmap.width, pixmap.height), pixmap.samples))
    command = [executable, "stdin", "stdout", "-l", "spa", "--psm", "6"]
    if (TESSDATA / "spa.traineddata").is_file():
        command.extend(["--tessdata-dir", str(TESSDATA)])
    best = ("", 0, -1)
    for orientation in (0, 90, 270, 180):
        angle = orientation + deskew_angle(image.rotate(orientation, expand=True))
        buffer = io.BytesIO()
        image.rotate(angle, expand=True, fillcolor=255, resample=Image.Resampling.BICUBIC).save(
            buffer, format="PNG"
        )
        result = subprocess.run(
            command,
            input=buffer.getvalue(),
            capture_output=True,
            timeout=OCR_TIMEOUT,
            env={**os.environ, "OMP_THREAD_LIMIT": "1"},
        )
        if result.returncode:
            raise ValueError("OCR en español no disponible. Verificar idioma spa o revisar la página.")
        text = result.stdout.decode("utf-8", errors="replace")
        fields = fields_for(text)
        score = len(fields) * 100 + min(99, len(re.findall(r"[a-zA-Z]{3,}", text)))
        if score > best[2]:
            best = (text, angle, score)
        if "acta" in fields and len(fields) >= 3:
            break
    return best[:2]


def read_page(page, allow_ocr=True):
    text = page.get_text(sort=True)
    method, angle, issue = "texto", 0, ""
    if not text.strip() or (not fields_for(text) and page.get_images()):
        try:
            if not allow_ocr:
                raise ValueError("Revisar visualmente la página sin texto legible.")
            text, angle = recognize(page)
            method = "ocr"
            issue = "Confirmar visualmente los datos leídos por OCR."
        except (ValueError, OSError, subprocess.TimeoutExpired) as error:
            issue = str(error) if isinstance(error, ValueError) else "No se completó el OCR. Revisar la imagen."
            method = "visual"
    return text, method, angle, issue


def inspect_document(path, allow_ocr=True):
    if not 0 < path.stat().st_size <= MAX_BYTES:
        raise ValueError("Archivo vacío o mayor de 64 MiB. Revisar antes de procesar.")
    with path.open("rb") as stream:
        header = stream.read(10)
    kind = next((name for prefix, name in FORMATS.items() if header.startswith(prefix)), None)
    if not kind:
        raise ValueError("El contenido no es PDF, JPEG ni PNG.")
    pages = []
    with pymupdf.open(stream=path.read_bytes(), filetype=kind) as document:
        if document.needs_pass:
            raise ValueError("Documento protegido. Aportar una copia legible.")
        if not 0 < len(document) <= MAX_PAGES:
            raise ValueError("Revisar la cantidad de páginas. Máximo 200.")
        for page in document:
            text, method, angle, issue = read_page(page, allow_ocr)
            fields = fields_for(text, page if method == "texto" else None)
            category = next(
                (name for name, pattern in DOCUMENT_TYPES if re.search(pattern, text, re.I)), "sin-identificar"
            )
            if len({item["valor"] for item in fields.get("acta", [])}) != 1 and not issue:
                issue = "Confirmar a qué expediente pertenece esta página."
            pages.append(
                dict(
                    pagina=page.number + 1,
                    tipo=category,
                    metodo=method,
                    giro=angle,
                    campos=fields,
                    lectura={
                        field: ("ilegible" if method == "visual" else "ausente")
                        if field not in fields
                        else "contradictorio"
                        if len({item["valor"] for item in fields[field]}) > 1
                        else "dudoso"
                        if method == "ocr"
                        else "leido"
                        for field in FIELD_PATTERNS
                    },
                    pendiente=issue,
                )
            )
    return {"formato": kind, "paginas": pages}
