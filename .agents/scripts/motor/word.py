"""Salida DOCX editable con enlaces negros, listas y control de paginación."""

from copy import deepcopy

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor
from lxml import html

BLACK = RGBColor(0, 0, 0)
HEADINGS = {f"h{level}" for level in range(1, 7)}
LIST_TAGS = {"ul", "ol"}
LIST_ITEM_BLOCKS = LIST_TAGS | {"p"}
LIST_INDENT = Mm(6)


def inline(paragraph, element, styles=()):
    def append(text):
        if text:
            run = paragraph.add_run(text.replace("\n", " "))
            if "strong" in styles:
                run.bold = True
            if "em" in styles:
                run.italic = True
            if "sup" in styles:
                run.font.superscript = True

    append(element.text)
    for child in element:
        if child.tag == "br":
            paragraph.add_run().add_break()
        elif child.tag == "a":
            target = child.get("href", "")
            if not target.startswith(("https://", "http://")):
                raise ValueError("Revisar el destino de un enlace antes de exportar.")
            link = OxmlElement("w:hyperlink")
            link.set(
                qn("r:id"), paragraph.part.relate_to(target, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
            )
            run = paragraph.add_run(child.text_content(), style="Hyperlink")
            run.font.color.rgb = BLACK
            run.underline = False
            run.font.superscript = "sup" in styles
            link.append(run._r)
            paragraph._p.append(link)
        else:
            inline(paragraph, child, (*styles, child.tag))
        append(child.tail)


def list_item_blocks(item):
    """Separa párrafos y sublistas sin modificar el HTML que luego se coteja con el DOCX."""
    if not any(child.tag in LIST_ITEM_BLOCKS for child in item):
        yield item
        return
    paragraph = html.Element("p")
    paragraph.text = item.text
    for child in item:
        if child.tag in LIST_ITEM_BLOCKS:
            if len(paragraph) or (paragraph.text or "").strip():
                yield paragraph
            yield child
            paragraph = html.Element("p")
            paragraph.text = child.tail
        else:
            paragraph.append(deepcopy(child))
    if len(paragraph) or (paragraph.text or "").strip():
        yield paragraph


def render_list(document, element, level=1):
    """Numera cada lista por separado y alinea las continuaciones con el texto de su nivel."""
    for index, item in enumerate(element.findall("li"), 1):
        marker = f"{index}. " if element.tag == "ol" else "• "
        for block in list_item_blocks(item):
            if block.tag in LIST_TAGS:
                render_list(document, block, level + 1)
                continue
            paragraph = document.add_paragraph()
            paragraph.paragraph_format.left_indent = level * LIST_INDENT
            if marker:
                paragraph.paragraph_format.first_line_indent = -LIST_INDENT
                paragraph.add_run(marker)
                marker = ""
            inline(paragraph, block)


def blocks(document, root):
    for element in root:
        if element.tag in HEADINGS:
            paragraph = document.add_heading(level=int(element.tag[1]))
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            paragraph.paragraph_format.keep_with_next = True
            inline(paragraph, element)
        elif element.tag in LIST_TAGS:
            render_list(document, element)
        elif element.tag == "table":
            rows = element.findall(".//tr")
            table = document.add_table(rows=0, cols=max(len(row) for row in rows))
            table.style = "Table Grid"
            for row in rows:
                target = table.add_row()
                properties = target._tr.get_or_add_trPr()
                properties.append(OxmlElement("w:cantSplit"))
                if row.getparent().tag == "thead":
                    properties.append(OxmlElement("w:tblHeader"))
                for cell, column in zip(target.cells, row):
                    inline(cell.paragraphs[0], column, ("strong",) if column.tag == "th" else ())
        elif element.tag in ("div", "blockquote"):
            blocks(document, element)
        elif element.tag != "hr":
            paragraph = document.add_paragraph()
            if element.text_content().startswith(("SEÑOR", "A la espera")):
                paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            paragraph.paragraph_format.widow_control = True
            paragraph.paragraph_format.keep_together = len(element.text_content()) < 160
            inline(paragraph, element)


def render_word(root, output):
    document = Document()
    section = document.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    section.left_margin, section.right_margin = Mm(25), Mm(21)
    section.top_margin = section.bottom_margin = Mm(21)
    normal = document.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for level in range(1, 7):
        font = document.styles[f"Heading {level}"].font
        font.color.rgb = BLACK
        font.size = Pt(13 if level == 1 else 12)
    for name in ("Hyperlink", "FollowedHyperlink"):
        style = (
            document.styles[name]
            if name in document.styles
            else document.styles.add_style(name, WD_STYLE_TYPE.CHARACTER)
        )
        style.font.color.rgb = BLACK
        style.font.underline = False
    blocks(document, root)
    document.save(output)
