"""Tests del verificador de rutas y patrones de los casos."""
import tempfile
import unittest
from pathlib import Path

from soporte import load_script
from expediente import CASE
from motor.storage import Workspace

verificar_rutas = load_script(".agents/scripts/verificar_rutas.py", "verificar_rutas")


class CasePathProblemsTest(unittest.TestCase):
    def test_datos_privados_aceptan_derivados_pero_respetan_el_limite_de_ruta(self):
        with tempfile.TemporaryDirectory() as directory:
            space = Workspace(Path(directory).resolve() / "Archivo de prueba")
            folder = space.cases / CASE
            folder.mkdir(parents=True)
            for name in ("descargo.md", "descargo.pdf", "descargo-2.docx", "Acta de infracción.pdf"):
                (folder / name).touch()
            prefix = folder.relative_to(space.root).as_posix() + "/"
            remaining = verificar_rutas.MAX_RELATIVE_PATH_LENGTH - len(prefix) - len(".pdf")
            boundary = folder / ("a" * remaining + ".pdf")
            boundary.touch()
            self.assertEqual(verificar_rutas.validate_data(space), [])
            boundary.rename(folder / ("b" + boundary.name))
            self.assertEqual(verificar_rutas.validate_data(space), ["Acortar la ruta del documento privado."])

    def test_valid_case_paths(self):
        for path in (
            "juzgados/faltas-3-avellaneda/anriquez-hernan/123-123-000489024-3/descargo.md",
            "juzgados/jait-la-plata/morales-diego/02-163-00572543-5/analisis.md",
            "juzgados/faltas-moron/mastantuono-maria/02-143-00051082-0/ACTA de INFRACCIÓN.pdf",
            "juzgados/por-identificar/sin-titular/02-046-00441513-1/notificacion.pdf",
        ):
            with self.subTest(path=path):
                self.assertEqual(verificar_rutas.case_path_problems(path), [])

    def test_invalid_levels_are_reported(self):
        problems = verificar_rutas.case_path_problems("juzgados/Juzgado Faltas 3/perez/ACTA-9/Descargo_Acta.md")
        joined = " ".join(problems)
        self.assertIn("<juzgado>", joined)
        self.assertIn("<persona>", joined)
        self.assertIn("<acta>", joined)
        self.assertIn("entregable", joined)

    def test_wrong_depth_is_reported(self):
        problems = verificar_rutas.case_path_problems("juzgados/faltas-3-avellaneda/anriquez-hernan/123-1/extra/x.md")
        self.assertEqual(len(problems), 1)
        self.assertIn("niveles", problems[0])

    def test_generated_pdf_next_to_its_markdown_is_reported(self):
        relative = "juzgados/faltas-3-avellaneda/anriquez-hernan/123-123-000489024-3/recurso-apelacion.pdf"
        original_root = verificar_rutas.PROJECT_ROOT
        with tempfile.TemporaryDirectory() as directory:
            verificar_rutas.PROJECT_ROOT = Path(directory)
            try:
                case_directory = Path(directory) / relative.rsplit("/", 1)[0]
                case_directory.mkdir(parents=True)
                (case_directory / "recurso-apelacion.md").write_text("x", encoding="utf-8")
                (case_directory / "recurso-apelacion.pdf").write_bytes(b"%PDF")
                problems = verificar_rutas.case_path_problems(relative)
            finally:
                verificar_rutas.PROJECT_ROOT = original_root
        self.assertTrue(any("PDF generado" in problem for problem in problems))


if __name__ == "__main__":
    unittest.main()
