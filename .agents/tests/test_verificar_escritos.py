"""Tests del verificador de descargos (regla redaccion-escrito.md)."""
import tempfile
import unittest
from pathlib import Path

from soporte import load_script

verificar_escritos = load_script(".agents/scripts/verificar_escritos.py", "verificar_escritos")

ACTA = "02-163-00572543-5"
LEY_13927 = "https://normas.gba.gob.ar/documentos/0YqDnfd0.html"
SECTIONS = "\n\n".join(f"## {number}. SECCIÓN\n\nTexto." for number in ("I", "II", "III", "IV", "V", "VI", "VIII", "IX"))
VALID_DESCARGO = f"""**FORMULA DESCARGO. PLANTEA NULIDAD. OFRECE PRUEBA.**

**NOMBRE APELLIDO**, DNI N° 1, con domicilio real en Calle 1, por derecho propio, en la causa de referencia a acta de infracción número **{ACTA}**, a V.S. respetuosamente se presenta y dice:

{SECTIONS}

Según el art. 28 de la [Ley 13.927]({LEY_13927}#:~:text=ART%C3%8DCULO%2028.), el equipo debe estar homologado.

## X. PETITORIO

1. Que se declare la nulidad.

A la espera de una resolución favorable a lo solicitado.
Saluda a Ud. Atentamente

## ANEXO — Normativa citada: textos oficiales consultados (07/10/2026)

| Norma | Artículos citados | Fuente oficial |
|---|---|---|
| Ley 13.927 | 28 | {LEY_13927}#:~:text=ART%C3%8DCULO%2028. |
"""


class CheckDescargoTest(unittest.TestCase):
    def check(self, content):
        with tempfile.TemporaryDirectory() as directory:
            descargo = Path(directory) / ACTA / "descargo.md"
            descargo.parent.mkdir()
            descargo.write_text(content, encoding="utf-8")
            return verificar_escritos.check_descargo(descargo)

    def test_valid_descargo_passes(self):
        problems, notices = self.check(VALID_DESCARGO)
        self.assertEqual(problems, [])
        self.assertEqual(notices, [])

    def test_header_with_procedural_domicile_or_sponsorship_fails(self):
        content = VALID_DESCARGO.replace("por derecho propio", "constituyendo domicilio procesal en X, con el patrocinio letrado de Y, por derecho propio")
        problems, _ = self.check(content)
        self.assertTrue(any("domicilio procesal" in problem for problem in problems))
        self.assertTrue(any("patrocinio" in problem for problem in problems))

    def test_cause_formula_must_use_folder_acta_number(self):
        problems, _ = self.check(VALID_DESCARGO.replace(f"**{ACTA}**", "**00-000-00000000-0**"))
        self.assertTrue(any("en la causa de referencia a acta de infracción número" in problem for problem in problems))

    def test_old_closing_fails_even_after_the_annex(self):
        problems, _ = self.check(VALID_DESCARGO + "\nSERÁ JUSTICIA\n")
        self.assertTrue(any("SERÁ JUSTICIA" in problem for problem in problems))

    def test_missing_closing_lines_fail(self):
        problems, _ = self.check(VALID_DESCARGO.replace("Saluda a Ud. Atentamente", ""))
        self.assertTrue(any("el cierre debe tener" in problem for problem in problems))

    def test_annex_and_body_norms_must_match(self):
        extra = "| Ley 24.449 | 44 | https://servicios.infoleg.gob.ar/infolegInternet/anexos/0-4999/818/texact.htm |\n"
        problems, _ = self.check(VALID_DESCARGO + extra)
        self.assertTrue(any("norma del anexo sin link en el cuerpo" in problem for problem in problems))

    def test_long_text_fragment_is_rejected(self):
        long_fragment = "Toda%20infracci%C3%B3n%20que%20se%20detecte%20en%20la%20v%C3%ADa%20p%C3%BAblica%20deber%C3%A1%20ser%20notificada"
        problems, _ = self.check(VALID_DESCARGO.replace("ART%C3%8DCULO%2028.", long_fragment))
        self.assertTrue(any("debe ser solo el encabezado" in problem for problem in problems))

    def test_unofficial_domain_is_rejected(self):
        problems, _ = self.check(VALID_DESCARGO.replace(LEY_13927, "https://example.com/ley.html"))
        self.assertTrue(any("dominio no oficial" in problem for problem in problems))

    def test_pending_data_is_a_notice_not_a_problem(self):
        problems, notices = self.check(VALID_DESCARGO.replace("Texto.", "Texto [COMPLETAR: dato].", 1))
        self.assertEqual(problems, [])
        self.assertEqual(len(notices), 1)


if __name__ == "__main__":
    unittest.main()
