"""Consultas de expedientes desde el agente, sin páginas web ni puertos locales."""

import shutil
import tempfile
import unittest
from pathlib import Path

from soporte import require_modules

require_modules("pymupdf")
from acta_sintetica import generate_fixture
from expediente import CASE, create_case
from motor.batches import inventory
from motor.queries import detail, list_cases, statistics
from motor.storage import Workspace


class ConsultasTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.space = Workspace(self.root)
        self.path, self.data = create_case(self.root)

    def test_resumen_separa_paginas_sin_acta_y_actas_con_contradicciones(self):
        import pymupdf

        inbox = self.root / "entrada"
        inbox.mkdir()
        generate_fixture(inbox / "acta.pdf", conflict=True)
        shutil.copyfile(inbox / "acta.pdf", inbox / "duplicado.pdf")
        (inbox / "dañado.pdf").write_bytes(b"archivo incompleto")
        with pymupdf.open() as receipt:
            receipt.new_page().insert_text((50, 70), "Constancia de recepción sin número de expediente")
            receipt.save(inbox / "constancia.pdf")
        report = inventory(self.space, "ensayo")
        self.assertEqual(report["archivos"], 4)
        self.assertEqual(report["actas"], 1)
        self.assertEqual(report["duplicados"], 1)
        self.assertEqual(report["errores"], 1)
        self.assertEqual(report["paginas_pendientes"], 1)
        self.assertEqual(len(report["pendientes"]), report["paginas_pendientes"])
        self.assertEqual(report["actas_con_consultas"], 1)
        self.assertEqual(report, inventory(self.space, "ensayo"))

    def test_consultar_sin_devolver_texto_interno(self):
        self.assertEqual(list_cases(self.space, {"buscar": "ejemplo"})["total"], 1)
        self.assertEqual(statistics(self.space, {"buscar": "ejemplo"})["total"], 1)
        self.assertEqual(list_cases(self.space, {"cargo": "velocidad"})["total"], 0)
        result = detail(self.space, CASE)
        self.assertEqual(result["problemas"], [])
        self.assertNotIn("analisis", result)
        self.assertNotIn("escrito", result)
        with self.assertRaises(ValueError):
            detail(self.space, "../fuera/carpeta")

    def test_paginacion_y_denominador_usan_el_mismo_conjunto(self):
        for number in range(2, 28):
            folder = self.path.parent.with_name(f"00-000-{number:08d}-0")
            folder.mkdir()
        first = list_cases(self.space, {})
        second = list_cases(self.space, {"pagina": first["pagina_siguiente"]})
        self.assertEqual(len(first["casos"]), 25)
        self.assertEqual(len(second["casos"]), 2)
        self.assertIsNone(second["pagina_siguiente"])
        self.assertEqual(len({item["caso"] for item in first["casos"] + second["casos"]}), 27)
        self.assertEqual(statistics(self.space, {})["total"], 27)
