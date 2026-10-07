"""Convierte un .md forense a PDF A4 con enlaces clicables."""
import re
import sys
from pathlib import Path

try:
    import markdown
    import pymupdf
except ImportError as import_error:
    raise SystemExit(
        f"md_to_pdf.py: falta la dependencia '{import_error.name}'. Preparar el entorno con "
        ".agents/scripts/setup.ps1 (Windows) o .agents/scripts/setup.sh (macOS/Linux) y ejecutar este script "
        "con el Python de .venv."
    ) from import_error

CSS = """
body { font-family: serif; font-size: 11pt; line-height: 1.45; text-align: justify; }
h2 { font-size: 12pt; margin-top: 12pt; }
table { border-collapse: collapse; width: 100%; font-size: 8pt; }
td, th { border: 1px solid #555; padding: 3px; text-align: left; vertical-align: top; }
th { font-weight: bold; } a { color: #0b4f9c; } li { margin-bottom: 2pt; }
"""
LIST_ITEM_PATTERN = re.compile(r"^\s*([-*]|\d+\.)\s")
SIGNATURE_LINE_PATTERN = re.compile(r"(?m)^_{5,}$")
BARE_URL_PATTERN = re.compile(r'(?<!href=")(?<!">)(https?://[^\s<"]+)')
PAGE_FORMAT = "a4"
# Márgenes en puntos: izquierdo, superior, derecho, inferior.
PAGE_MARGINS_PT = (70, 60, 60, 60)


def normalize_markdown(raw_markdown):
    """Separa listas pegadas a párrafos y evita que la línea de firma se vuelva <hr>."""
    raw_markdown = SIGNATURE_LINE_PATTERN.sub(lambda match: "\\_" * len(match.group(0)), raw_markdown)
    normalized_lines = []
    for line in raw_markdown.split("\n"):
        previous_line = normalized_lines[-1] if normalized_lines else ""
        if LIST_ITEM_PATTERN.match(line) and previous_line.strip() and not LIST_ITEM_PATTERN.match(previous_line):
            normalized_lines.append("")
        normalized_lines.append(line)
    return "\n".join(normalized_lines)


def main(source_path, output_path):
    raw_markdown = normalize_markdown(Path(source_path).read_text(encoding="utf-8"))
    html = markdown.markdown(raw_markdown, extensions=["tables", "nl2br"])
    html = BARE_URL_PATTERN.sub(r'<a href="\1">\1</a>', html)
    story = pymupdf.Story(html=html, user_css=CSS)
    page = pymupdf.paper_rect(PAGE_FORMAT)
    left, top, right, bottom = PAGE_MARGINS_PT
    content = page + (left, top, -right, -bottom)
    document = story.write_with_links(lambda rect_number, filled: (page, content, None))
    document.save(output_path)
    unique_urls = {link["uri"] for pdf_page in document for link in pdf_page.get_links() if link.get("uri")}
    print(output_path, document.page_count, "páginas;", len(unique_urls), "URLs únicas enlazadas")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
