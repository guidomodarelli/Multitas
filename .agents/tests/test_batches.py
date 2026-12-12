"""Pruebas reales de lectura, OCR opcional y reanudación de un lote."""

import shutil
import tempfile
import unittest
from pathlib import Path

from soporte import require_modules

require_modules("pymupdf", "PIL")

import pymupdf

from expediente import ACT, CASE
from motor.batches import inventory, archive
from motor.documents import TESSDATA, inspect_document
from motor.registries import match_equipment, registry_report, sheet_rows, sheet_url
from motor.storage import digest, Workspace


def synthetic_pdf(path, references):
    with pymupdf.open() as document:
        for identifier in references:
            page = document.new_page()
            page.insert_text(
                (55, 75),
                f"ACTA DE INFRACCION {identifier}\nTitular: Ana Ejemplo\nDominio: ZZ000ZZ\nJuzgado Demo",
                fontsize=17,
            )
        document.save(path)


class BatchTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.workspace = Workspace(Path(directory.name).resolve())
        self.workspace.inbox.mkdir()
        self.source = self.workspace.inbox / "acta.pdf"

    def test_ten_acts_duplicates_broken_and_recovery(self):
        identifiers = [f"00-000-{number:08d}-0" for number in range(1, 11)]
        synthetic_pdf(self.source, identifiers)
        checksum = digest(self.source)
        shutil.copyfile(self.source, self.workspace.inbox / "duplicado.pdf")
        (self.workspace.inbox / "roto.pdf").write_bytes(b"%PDF-danado")
        result = inventory(self.workspace, "prueba", allow_ocr=False)
        self.assertEqual(
            (result["archivos"], result["actas"], result["duplicados"], result["errores"]), (3, 10, 1, 1)
        )
        self.assertFalse(self.workspace.cases.exists())
        self.assertEqual(result, inventory(self.workspace, "prueba", allow_ocr=False))
        with self.assertRaisesRegex(ValueError, "página"):
            archive(self.workspace, "prueba", "acta.pdf", checksum, {CASE: [1]})
        links = {
            "jait-demo/ejemplo-ana/" + identifier: [index] for index, identifier in enumerate(identifiers, 1)
        }
        result = archive(self.workspace, "prueba", "acta.pdf", checksum, links)
        self.assertEqual(digest(self.workspace.root / result["destino"]), checksum)
        self.assertEqual(result, archive(self.workspace, "prueba", "acta.pdf", checksum, links))
        self.assertEqual(len(list(self.workspace.cases.rglob("*.pdf"))), 1)
        self.assertTrue((self.workspace.inbox / "duplicado.pdf").exists())
        resumed = inventory(self.workspace, "prueba", allow_ocr=False)
        self.assertEqual(resumed["duplicados"], 1)

    def test_conflict_and_changed_file_block_archiving(self):
        synthetic_pdf(self.source, [ACT])
        result = inventory(self.workspace, "prueba", allow_ocr=False)
        item = result["documentos"][0]
        self.assertEqual(item["paginas"][0]["metodo"], "texto")
        self.assertTrue(item["paginas"][0]["campos"]["acta"][0]["region"])
        with self.assertRaises(ValueError):
            archive(
                self.workspace,
                "prueba",
                "acta.pdf",
                digest(self.source),
                {"por-identificar/ejemplo-ana/" + ACT: [1]},
            )
        self.source.write_bytes(b"cambio")
        with self.assertRaisesRegex(ValueError, "Cambió"):
            archive(self.workspace, "prueba", "acta.pdf", item["sha256"], {CASE: [1]})
        self.assertFalse(self.workspace.cases.exists())

    @unittest.skipUnless(shutil.which("tesseract") and (TESSDATA / "spa.traineddata").is_file(), "OCR opcional")
    def test_spanish_ocr_on_rotated_image(self):
        synthetic_pdf(self.source, [ACT])
        image = self.workspace.inbox / "foto.png"
        with pymupdf.open(self.source) as document:
            document[0].get_pixmap(matrix=pymupdf.Matrix(2, 2).prerotate(90)).save(image)
        page = inspect_document(image)["paginas"][0]
        self.assertEqual(page["metodo"], "ocr")
        self.assertEqual(page["campos"]["acta"][0]["valor"], ACT)
        self.assertIn("visualmente", page["pendiente"])


class RegistriesTest(unittest.TestCase):
    def test_structured_match_retains_negative_evidence(self):
        table = (
            "marca,filtro-modelo,filtro-serie,ubicacion,vigencia\n"
            "Prueba,M,0001,Ruta 100 ascendente,01/01/2025 - 01/01/2026\n"
            "Prueba,M,0001,Ruta 100 ascendente,02/01/2026 - 31/12/2026\n"
        )
        query = dict(
            marca="Prueba",
            modelo="M",
            serie="0001",
            lugar="Ruta 100",
            sentido="ascendente",
            fecha_hecho="2026-10-15",
        )
        result = match_equipment(sheet_rows(table.encode()), query)
        self.assertEqual(result["estado"], "exacta")
        self.assertEqual([item["coincide"]["fecha"] for item in result["coincidencias"]], [False, True])
        self.assertEqual(
            match_equipment(sheet_rows(table.encode()), dict(query, marca="Otra"))["estado"], "parcial"
        )
        self.assertEqual(match_equipment(sheet_rows(table.encode()), dict(query, lugar="Ruta 1"))["estado"], "parcial")
        self.assertIn("sheet=Prueba", sheet_url('{"idSpread":"abc","hojaNombre":"Prueba"}'))

    def test_offline_does_not_prove_absence(self):
        def offline(url):
            self.assertNotIn("privado", url)
            raise OSError("sin red")

        results = registry_report(dict(serie="privado", fecha_hecho="2026-10-15"), offline)
        self.assertTrue(
            all(item["estado"] in {"pendiente de cotejo manual", "fuente inaccesible"} for item in results)
        )
