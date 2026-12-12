"""Tests del verificador de descargos (regla redaccion-escrito.md: sin anexo; fuentes en analisis.md)."""
import tempfile
import unittest
from pathlib import Path

from soporte import load_script
from expediente import SOURCE, create_case, write_analysis
from motor.storage import digest

verificar_escritos = load_script(".agents/scripts/verificar_escritos.py", "verificar_escritos")

ACTA = "02-163-00572543-5"
LEY_13927 = "https://normas.gba.gob.ar/documentos/0YqDnfd0.html"
SECTIONS = "\n\n".join(f"## {number}. SECCIÓN\n\nTexto." for number in ("I", "II", "III", "IV", "V", "VI", "VIII", "IX"))
VALID_DESCARGO = f"""**FORMULA DESCARGO. PLANTEA NULIDAD. OFRECE PRUEBA.**

SEÑOR JUEZ ADMINISTRATIVO DE INFRACCIONES DE TRÁNSITO  
PROVINCIA DE BUENOS AIRES – JURISDICCIÓN LA PLATA

**S/D**

Por la presente, yo, **NOMBRE APELLIDO**, DNI N° 1, con domicilio real en Calle 1, por derecho propio, en la causa de referencia a acta de infracción número **{ACTA}**, a V.S. respetuosamente me presento y digo:

{SECTIONS}

Según el art. 28 de la [Ley 13.927]({LEY_13927}#:~:text=ART%C3%8DCULO%2028.), el equipo debe estar homologado.

## X. PETITORIO

1. Que se declare la nulidad.

A la espera de una resolución favorable a lo solicitado.
Saludo a Ud. Atentamente
"""
ANALYSIS = f"""# Análisis

## 4. Fuentes normativas verificadas

| Norma | Artículos usados | Fuente oficial |
|---|---|---|
| Ley 13.927 | 28 | {LEY_13927} |
"""
ANNEX = f"""
**ANEXO — Normativa citada: textos oficiales consultados (07/10/2026)**

| Norma | Artículos citados | Fuente oficial |
|---|---|---|
| Ley 13.927 | 28 | {LEY_13927} |
"""


class CheckDescargoTest(unittest.TestCase):
    def test_entrega_exige_el_pasaje_exacto_aunque_coincida_la_norma(self):
        with tempfile.TemporaryDirectory() as directory:
            path, review = create_case(directory)
            self.assertEqual(verificar_escritos.check_descargo(path, delivery=True)[0], [])
            change = SOURCE.replace("28.", "29.")
            path.write_text(path.read_text(encoding="utf-8").replace(SOURCE, change), encoding="utf-8")
            review["huella"] = digest(path)
            write_analysis(path.parent, review)
            problems, _ = verificar_escritos.check_descargo(path, delivery=True)
            self.assertTrue(any("artículo 29" in problem for problem in problems))
            self.assertFalse(any(change in problem for problem in problems))

    def test_guardar_un_borrador_no_interfiere_en_la_entrega_del_otro_expediente(self):
        with tempfile.TemporaryDirectory() as directory:
            path, _ = create_case(directory)
            draft = path.parent.with_name("00-000-00000002-0")
            draft.mkdir()
            incomplete = draft / "descargo.md"
            original = "Borrador de trabajo [COMPLETAR]"
            incomplete.write_text(original, encoding="utf-8")
            self.assertTrue(verificar_escritos.check_descargo(incomplete, delivery=True)[0])
            self.assertEqual(verificar_escritos.check_descargo(path, delivery=True)[0], [])
            self.assertEqual(incomplete.read_text(encoding="utf-8"), original)

    def check(self, content, analysis=ANALYSIS):
        with tempfile.TemporaryDirectory() as directory:
            case_directory = Path(directory) / ACTA
            case_directory.mkdir()
            (case_directory / "descargo.md").write_text(content, encoding="utf-8")
            if analysis is not None:
                (case_directory / "analisis.md").write_text(analysis, encoding="utf-8")
            return verificar_escritos.check_descargo(case_directory / "descargo.md")

    def test_valid_descargo_passes(self):
        self.assertEqual(self.check(VALID_DESCARGO), ([], []))

    def test_proof_section_requires_explicit_authorization_to_omit(self):
        content = VALID_DESCARGO.replace("## VIII. SECCIÓN", "## SECCIÓN SUPRIMIDA")
        authorization = "omitir_acapite_prueba: autorizado-por-usuario"
        for analysis, accepted in (
            (ANALYSIS, False),
            (ANALYSIS + "\n" + authorization, False),
            ("---\n" + authorization + "\n---\n" + ANALYSIS, True),
        ):
            with self.subTest(accepted=accepted, analysis=analysis[:50]):
                problems, _ = self.check(content, analysis=analysis)
                self.assertEqual("falta la sección VIII." in problems, not accepted)

    def test_heading_without_optional_title_passes(self):
        content = VALID_DESCARGO.split("\n\n", 1)[1]
        self.assertEqual(self.check(content), ([], []))

    def test_required_heading_parts_are_checked(self):
        for old, new, expected in (
            ("SEÑOR JUEZ ADMINISTRATIVO DE INFRACCIONES DE TRÁNSITO", "Señor Juez", "destinatario"),
            ("JURISDICCIÓN LA PLATA", "JURISDICCIÓN <jurisdicción>", "jurisdicción concreta"),
            ("**S/D**", "S/D", "S/D en negrita"),
            ("Por la presente, yo,", "", "presentación debe comenzar"),
        ):
            with self.subTest(part=old):
                problems, _ = self.check(VALID_DESCARGO.replace(old, new))
                self.assertTrue(any(expected in problem for problem in problems))

    def test_third_person_header_is_rejected(self):
        problems, _ = self.check(VALID_DESCARGO.replace("me presento y digo", "se presenta y dice"))
        self.assertTrue(any("primera persona" in problem for problem in problems))

    def test_third_person_closing_is_rejected(self):
        problems, _ = self.check(VALID_DESCARGO.replace("Saludo a Ud. Atentamente", "Saluda a Ud. Atentamente"))
        self.assertTrue(any("el cierre debe tener" in problem for problem in problems))

    def test_annex_is_rejected(self):
        problems, _ = self.check(VALID_DESCARGO + ANNEX)
        self.assertTrue(any("no lleva anexo" in problem for problem in problems))
        self.assertTrue(any("debe terminar con el cierre" in problem for problem in problems))

    def test_header_with_procedural_domicile_or_sponsorship_fails(self):
        content = VALID_DESCARGO.replace("por derecho propio", "constituyendo domicilio procesal en X, con el patrocinio letrado de Y, por derecho propio")
        problems, _ = self.check(content)
        self.assertTrue(any("domicilio procesal" in problem for problem in problems))
        self.assertTrue(any("patrocinio" in problem for problem in problems))

    def test_cause_formula_must_use_folder_acta_number(self):
        problems, _ = self.check(VALID_DESCARGO.replace(f"**{ACTA}**", "**00-000-00000000-0**"))
        self.assertTrue(any("en la causa de referencia a acta de infracción número" in problem for problem in problems))

    def test_old_closing_formulas_fail(self):
        problems, _ = self.check(VALID_DESCARGO.replace("A la espera", "Proveer de conformidad.\n\nSERÁ JUSTICIA\n\nA la espera"))
        self.assertTrue(any("SERÁ JUSTICIA" in problem for problem in problems))
        self.assertTrue(any("Proveer de conformidad" in problem for problem in problems))

    def test_missing_closing_lines_fail(self):
        problems, _ = self.check(VALID_DESCARGO.replace("Saludo a Ud. Atentamente", ""))
        self.assertTrue(any("el cierre debe tener" in problem for problem in problems))

    def test_linked_norm_must_be_registered_in_analysis_sources(self):
        problems, _ = self.check(VALID_DESCARGO, analysis=ANALYSIS.replace(LEY_13927, "https://normas.gba.gob.ar/documentos/otra.html"))
        self.assertTrue(any("Fuentes normativas verificadas" in problem for problem in problems))

    def test_missing_analysis_is_reported(self):
        problems, _ = self.check(VALID_DESCARGO, analysis=None)
        self.assertTrue(any("falta analisis.md" in problem for problem in problems))

    def test_heading_fragment_with_reference_is_accepted(self):
        heading = "ART%C3%8DCULO%2028%20(refiere%20a%20los%20art%C3%ADculos%2051%20y%2052%20de%20la%20Ley%20Nacional%20N%C2%BA%2024.449)"
        self.assertEqual(self.check(VALID_DESCARGO.replace("ART%C3%8DCULO%2028.", heading))[0], [])

    def test_quoted_passage_and_ranges_are_rejected(self):
        passage = "Toda%20infracci%C3%B3n%20que%20se%20detecte%20en%20la%20v%C3%ADa%20p%C3%BAblica%20excepto%20que%20sea%20obtenida%20a%20trav%C3%A9s%20de%20instrumentos%20cinem%C3%B3metros%20fijos%20autom%C3%A1ticos"
        for fragment in (passage, "ART%C3%8DCULO%2028.,ART%C3%8DCULO%2029."):
            with self.subTest(fragment=fragment[:30]):
                problems, _ = self.check(VALID_DESCARGO.replace("ART%C3%8DCULO%2028.", fragment))
                self.assertTrue(any("debe ser solo el encabezado" in problem for problem in problems))

    def test_unofficial_domain_is_rejected(self):
        problems, _ = self.check(VALID_DESCARGO.replace(LEY_13927, "https://example.com/ley.html"))
        self.assertTrue(any("dominio no oficial" in problem for problem in problems))

    def test_inti_registry_is_accepted_but_lookalikes_are_rejected(self):
        for host, accepted in (
            ("www.inti.gob.ar", True),
            ("inti.gob.ar", True),
            ("www.inti.gob.ar.example.com", False),
            ("falso-inti.gob.ar", False),
        ):
            with self.subTest(host=host):
                registry = f"https://{host}/assets/uploads/files/metrologia-legal/Cinemometros-2025.xlsx"
                content = VALID_DESCARGO.replace(LEY_13927, registry)
                analysis = ANALYSIS.replace(LEY_13927, registry)
                problems, _ = self.check(content, analysis=analysis)
                domain_problems = [p for p in problems if "dominio no oficial" in p]
                self.assertEqual(bool(domain_problems), not accepted)

    def test_pending_data_is_a_notice_not_a_problem(self):
        problems, notices = self.check(VALID_DESCARGO.replace("Texto.", "Texto [COMPLETAR: dato].", 1))
        self.assertEqual(problems, [])
        self.assertEqual(len(notices), 1)


if __name__ == "__main__":
    unittest.main()
