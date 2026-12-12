"""Tests de la extracción de artículos (skill verificar-normativa)."""
import unittest

from soporte import load_script

extraer_articulo = load_script(".agents/skills/verificar-normativa/scripts/extraer_articulo.py", "extraer_articulo")

NORM_TEXT = (
    "ARTICULO 27. — CONDICIONES. Texto del 27. "
    "ARTÍCULO 28.- (Texto según Ley 15.002) CONTROL DE INFRACCIONES. Ver el artículo 22 de la Ley 24.449 y el "
    "artículo 51 de esta ley. "
    "ARTÍCULO 28 Bis.- Señalización con 500 metros de antelación. "
    "ARTÍCULO 29.- CREACIÓN. Texto del 29. "
    "ANEXO V ARTÍCULO 22 (refiere al artículo 44 de la Ley Nacional nº 24.449) inciso a). Por no respetar "
    "las luces de los semáforos. ARTÍCULO 23 (refiere al artículo 45) Multicarriles."
)


class FindArticleTest(unittest.TestCase):
    def test_extracts_article_until_next_heading(self):
        occurrences = extraer_articulo.find_article(NORM_TEXT, "28")
        self.assertEqual(len(occurrences), 1)
        self.assertTrue(occurrences[0][1].startswith("ARTÍCULO 28.-"))
        self.assertIn("CONTROL DE INFRACCIONES", occurrences[0][1])
        self.assertNotIn("Bis", occurrences[0][1])

    def test_suffixed_article_is_found_only_when_requested(self):
        occurrences = extraer_articulo.find_article(NORM_TEXT, "28 bis")
        self.assertEqual(len(occurrences), 1)
        self.assertIn("500 metros", occurrences[0][1])
        self.assertNotIn("CREACIÓN", occurrences[0][1])

    def test_cross_references_are_not_headings(self):
        # "artículo 22 de la Ley 24.449" y "artículo 51 de esta ley" son referencias, no encabezados.
        self.assertEqual(extraer_articulo.find_article(NORM_TEXT, "51"), [])
        occurrences = extraer_articulo.find_article(NORM_TEXT, "22")
        self.assertEqual(len(occurrences), 1)
        self.assertIn("refiere al artículo 44", occurrences[0][1])

    def test_heading_with_parenthesis_reference_is_not_cut_by_its_own_reference(self):
        article = extraer_articulo.find_article(NORM_TEXT, "22")[0][1]
        self.assertIn("semáforos", article)
        self.assertNotIn("Multicarriles", article)

    def test_select_repeated_and_compare_negations(self):
        page = '<p id="principal">ARTÍCULO 3.- a) No corresponde. b) Otro.</p><p>ANEXO ARTÍCULO 3.- Texto.</p>'
        with self.assertRaisesRegex(ValueError, "inequívoca"):
            extraer_articulo.select_passage(page, "3")
        self.assertIn("No corresponde", extraer_articulo.select_passage(page, "3", "#principal", "a)", "No  corresponde."))
        with self.assertRaisesRegex(ValueError, "cita"):
            extraer_articulo.select_passage(page, "3", "#principal", "a)", "Corresponde.")
        self.assertEqual(len(extraer_articulo.find_article("ARTÍCULO 28.- Véase el artículo 28.", "28")), 1)

    def test_missing_article_returns_empty(self):
        self.assertEqual(extraer_articulo.find_article(NORM_TEXT, "999"), [])


if __name__ == "__main__":
    unittest.main()
