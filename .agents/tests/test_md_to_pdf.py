"""Tests de la conversión a PDF (skill generar-pdf). Requieren el entorno .venv (PyMuPDF y markdown)."""
import tempfile
import unittest
from pathlib import Path

from soporte import load_script

try:
    md_to_pdf = load_script(".agents/skills/generar-pdf/scripts/md_to_pdf.py", "md_to_pdf")
except SystemExit:
    md_to_pdf = None

LEY_24449 = "https://servicios.infoleg.gob.ar/infolegInternet/anexos/0-4999/818/texact.htm"
SAMPLE = f"""Según la [Ley 24.449]({LEY_24449}), en un párrafo largo que obliga a cortar renglones varias veces para
que el link pueda caer al final de una línea y comprobar que no queda partido en varios rectángulos.

## 4. Fuentes normativas verificadas

| Norma | Artículos citados | Fuente oficial |
|---|---|---|
| **Ley 24.449** (texto actualizado) | 44 inc. a, 77 inc. o | {LEY_24449} |
"""


@unittest.skipUnless(md_to_pdf, "falta el entorno .venv (PyMuPDF y markdown)")
class MarkdownPreparationTest(unittest.TestCase):
    def test_front_matter_is_not_printed(self):
        raw = "---\nestado: en-preparacion\nvencimiento_descargo: 2026-10-13\n---\n\n# Análisis\n\nTexto.\n\n---\n\nFinal."
        normalized = md_to_pdf.normalize_markdown(raw)
        self.assertTrue(normalized.startswith("# Análisis"))
        self.assertNotIn("estado:", normalized)
        self.assertIn("---\n\nFinal.", normalized)  # Las reglas horizontales del cuerpo se conservan.

    def test_short_link_texts_use_non_breaking_spaces(self):
        prepared = md_to_pdf.keep_short_link_texts_together(f"[Ley 24.449]({LEY_24449})")
        self.assertEqual(prepared, f"[Ley 24.449]({LEY_24449})")

    def test_long_link_texts_keep_normal_spaces(self):
        long_text = "Convención " * 10
        prepared = md_to_pdf.keep_short_link_texts_together(f"[{long_text}]({LEY_24449})")
        self.assertNotIn(" ", prepared)

    def test_source_tables_become_blocks_and_other_tables_stay(self):
        other_table = "| Dato | Valor |\n|---|---|\n| Acta | 1 |\n"
        converted = md_to_pdf.source_tables_to_blocks(SAMPLE + "\n" + other_table)
        self.assertNotIn("| Fuente oficial |", converted)
        self.assertIn('<div class="fuente" markdown="1">', converted)
        self.assertIn("**Ley 24.449** (texto actualizado) — Artículos citados: 44 inc. a, 77 inc. o", converted)
        self.assertNotIn("****", converted)
        self.assertIn("| Dato | Valor |", converted)


@unittest.skipUnless(md_to_pdf, "falta el entorno .venv (PyMuPDF y markdown)")
class GeneratedPdfLinksTest(unittest.TestCase):
    def test_each_link_is_one_rectangle_per_line_and_annex_url_fits_one_line(self):
        import pymupdf

        with tempfile.TemporaryDirectory() as directory:
            source, output = Path(directory) / "descargo.md", Path(directory) / "descargo.pdf"
            source.write_text(SAMPLE, encoding="utf-8")
            md_to_pdf.main(str(source), str(output))
            document = pymupdf.open(output)
            rectangles = [link["from"] for page in document for link in page.get_links() if link.get("uri") == LEY_24449]
            document.close()
        # Una aparición en el cuerpo y otra en el anexo: dos rectángulos, sin cortes por palabra ni por espacio.
        self.assertEqual(len(rectangles), 2)


if __name__ == "__main__":
    unittest.main()
