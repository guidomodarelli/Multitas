"""Convierte un .md forense a PDF A4 con enlaces clicables."""
import re
import sys
from pathlib import Path
from html import escape, unescape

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
h1, h2, h3, h4, h5, h6 { text-align: left; page-break-after: avoid; }
p { orphans: 2; widows: 2; }
h1 { font-size: 13pt; line-height: 1.25; margin-bottom: 12pt; }
h2 { font-size: 12pt; margin-top: 12pt; }
table { border-collapse: collapse; width: 100%; font-size: 8pt; }
td, th { border: 1px solid #555; padding: 3px; text-align: left; vertical-align: top; }
th { font-weight: bold; } a:link, a:visited { color: #000000; text-decoration: none; } li { margin-bottom: 2pt; }
.fuente { font-size: 8pt; margin: 0 0 5pt 0; text-align: left; }
"""
# Delimitador del bloque inicial de datos de seguimiento de analisis.md (ver organizacion-casos.md).
FRONT_MATTER_DELIMITER = "---"
# Última columna de la tabla "Fuentes normativas verificadas" del análisis interno.
SOURCE_COLUMN_HEADER = "fuente oficial"
TABLE_SEPARATOR_PATTERN = re.compile(r"^\|?\s*:?-{3,}")
LIST_ITEM_PATTERN = re.compile(r"^\s*([-*]|\d+\.)\s")
SIGNATURE_LINE_PATTERN = re.compile(r"(?m)^_{5,}$")
BARE_URL_PATTERN = re.compile(r'(?<!href=")(?<!">)(https?://[^\s<"]+)')
VISIBLE_URL_PATTERN = re.compile(r">(https?://[^<]+)</a>")
URL_BREAK_INTERVAL = 16
# Link de Markdown: [texto](url).
MARKDOWN_LINK_PATTERN = re.compile(r"\[([^\]\n]+)\]\((https?://[^)\s]+)\)")
NON_BREAKING_SPACE = " "
# Hasta este largo, el texto de un link no se corta entre renglones (por ejemplo, "Ley 13.927").
MAX_NON_BREAKING_LINK_TEXT_LENGTH = 60
# Tolerancias para unir los rectángulos de un mismo link: misma línea y huecos de hasta un espacio.
SAME_LINE_TOLERANCE_PT = 2.0
MAX_WORD_GAP_PT = 8.0
PAGE_FORMAT = "a4"
# Márgenes en puntos: izquierdo, superior, derecho, inferior.
PAGE_MARGINS_PT = (70, 60, 60, 60)


def strip_front_matter(raw_markdown):
    """Quita el bloque inicial "---" de datos de seguimiento (estado, vencimientos), que no se imprime."""
    lines = raw_markdown.split("\n")
    if lines and lines[0].strip() == FRONT_MATTER_DELIMITER:
        for index, line in enumerate(lines[1:], start=1):
            if line.strip() == FRONT_MATTER_DELIMITER:
                return "\n".join(lines[index + 1:]).lstrip("\n")
    return raw_markdown


def normalize_markdown(raw_markdown):
    """Quita los datos de seguimiento, separa listas pegadas a párrafos y evita que la línea de firma se vuelva <hr>."""
    raw_markdown = strip_front_matter(raw_markdown)
    raw_markdown = SIGNATURE_LINE_PATTERN.sub(lambda match: "\\_" * len(match.group(0)), raw_markdown)
    normalized_lines = []
    for line in raw_markdown.split("\n"):
        previous_line = normalized_lines[-1] if normalized_lines else ""
        if LIST_ITEM_PATTERN.match(line) and previous_line.strip() and not LIST_ITEM_PATTERN.match(previous_line):
            normalized_lines.append("")
        normalized_lines.append(line)
    return "\n".join(normalized_lines)


def table_cells(line):
    """Celdas de una fila de tabla Markdown ("| a | b |" -> ["a", "b"])."""
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def source_tables_to_blocks(raw_markdown):
    """Presenta las tablas de fuentes como bloques a todo el ancho de la página.

    En una columna angosta, las URL largas se cortan en varios renglones y parecen links distintos.
    MuPDF ignora los anchos de columna, así que cada fila se convierte en un párrafo: la norma y sus
    artículos en un renglón y la URL completa debajo. Solo cambia el PDF; el .md conserva la tabla.
    """
    lines = raw_markdown.split("\n")
    output = []
    index = 0
    while index < len(lines):
        line = lines[index]
        is_source_table = (
            line.lstrip().startswith("|")
            and table_cells(line)[-1].lower() == SOURCE_COLUMN_HEADER
            and index + 1 < len(lines)
            and TABLE_SEPARATOR_PATTERN.match(lines[index + 1].strip())
        )
        if not is_source_table:
            output.append(line)
            index += 1
            continue
        headers = table_cells(line)
        index += 2
        while index < len(lines) and lines[index].lstrip().startswith("|"):
            cells = table_cells(lines[index])
            details = "; ".join(f"{header}: {cell}" for header, cell in zip(headers[1:-1], cells[1:-1]) if cell)
            # Si la celda ya trae negrita, no se la vuelve a envolver (quedaría "****").
            norm = cells[0] if "**" in cells[0] else f"**{cells[0]}**"
            title = norm + (f" — {details}" if details else "")
            output.extend(["", '<div class="fuente" markdown="1">', title, cells[-1], "</div>", ""])
            index += 1
    return "\n".join(output)


def keep_short_link_texts_together(raw_markdown):
    """Usa espacios indivisibles en los textos de link cortos para que no se partan entre dos renglones."""
    def join_words(match):
        text, url = match.group(1), match.group(2)
        if len(text) <= MAX_NON_BREAKING_LINK_TEXT_LENGTH:
            text = text.replace(" ", NON_BREAKING_SPACE)
        return f"[{text}]({url})"

    return MARKDOWN_LINK_PATTERN.sub(join_words, raw_markdown)


def merge_link_rectangles(document):
    """Une los rectángulos de un mismo link en un solo rectángulo por renglón.

    PyMuPDF crea un rectángulo por palabra y otro por cada espacio, así que un link como "Ley 13.927"
    queda partido y parece varios links distintos. Devuelve la cantidad de rectángulos antes y después.
    """
    total_before = total_after = 0
    for page in document:
        uri_links = [link for link in page.get_links() if link.get("uri")]
        uri_links.sort(key=lambda link: (link["uri"], round(link["from"].y0), link["from"].x0))
        merged = []
        for link in uri_links:
            rect = link["from"]
            if merged:
                last_uri, last_rect = merged[-1]
                same_line = (
                    abs(last_rect.y0 - rect.y0) <= SAME_LINE_TOLERANCE_PT
                    and abs(last_rect.y1 - rect.y1) <= SAME_LINE_TOLERANCE_PT
                )
                if last_uri == link["uri"] and same_line and rect.x0 - last_rect.x1 <= MAX_WORD_GAP_PT:
                    merged[-1] = (last_uri, last_rect | rect)
                    continue
            merged.append((link["uri"], pymupdf.Rect(rect)))
        for link in uri_links:
            page.delete_link(link)
        for uri, rect in merged:
            page.insert_link({"kind": pymupdf.LINK_URI, "from": rect, "uri": uri})
        total_before += len(uri_links)
        total_after += len(merged)
    return total_before, total_after


def wrap_visible_url(match):
    """Permite cortar URL largas sin modificar su destino clicable."""
    url = unescape(match.group(1))
    pieces = [escape(url[index:index + URL_BREAK_INTERVAL]) for index in range(0, len(url), URL_BREAK_INTERVAL)]
    return ">" + "\u200b".join(pieces) + "</a>"


def render_html(markdown_text):
    """Conversión compartida con Word, sin datos de control ni registros internos."""
    markdown_text = re.sub(r"(?ms)^```(?:revision|actuacion)\n.*?^```\s*$", "", markdown_text)
    raw_markdown = normalize_markdown(markdown_text)
    raw_markdown = keep_short_link_texts_together(raw_markdown)
    raw_markdown = source_tables_to_blocks(raw_markdown)
    html = markdown.markdown(raw_markdown, extensions=["tables", "nl2br", "md_in_html"])
    html = BARE_URL_PATTERN.sub(r'<a href="\1">\1</a>', html)
    html = VISIBLE_URL_PATTERN.sub(wrap_visible_url, html)
    return html


def render_pdf(html, output_path):
    page = pymupdf.paper_rect(PAGE_FORMAT)
    left, top, right, bottom = PAGE_MARGINS_PT
    content = page + (left, top, -right, -bottom)
    def layout(markup):
        story = pymupdf.Story(html=markup, user_css=CSS)
        return story.write_with_links(lambda rect_number, filled: (page, content, None))

    document = layout(html)
    if len(document) > 1 and "Saludo a Ud." in document[-1].get_text() and "A la espera" not in document[-1].get_text():
        document.close()
        marker = "<p>A la espera"
        if "<h2>X." in html and len(html.split("<h2>X.")[-1]) < 700:
            marker = "<h2>X."
        document = layout(html.replace(marker, marker.replace(">", ' style="page-break-before:always">'), 1))
    rectangles_before, rectangles_after = merge_link_rectangles(document)
    document.save(output_path)
    unique_urls = {link["uri"] for pdf_page in document for link in pdf_page.get_links() if link.get("uri")}
    pages = document.page_count
    document.close()
    return pages, unique_urls, rectangles_before, rectangles_after


def main(source_path, output_path):
    pages, unique_urls, rectangles_before, rectangles_after = render_pdf(
        render_html(Path(source_path).read_text(encoding="utf-8")), output_path)
    print(
        output_path, pages, "páginas;", len(unique_urls), "URLs únicas enlazadas;",
        f"rectángulos de link unidos: {rectangles_before} -> {rectangles_after}",
    )


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
