"""A3. Comprobación de documentos sintéticos y reanudación sin reasignar originales."""

import shutil
import tempfile
import unittest
from pathlib import Path

from soporte import require_modules

require_modules("pymupdf", "PIL")
import pymupdf
from PIL import Image

from expediente import ACT, CASE
from motor.batches import archive, inventory
from motor.documents import TESSDATA, inspect_document
from motor.storage import Workspace, digest

OTHER = "00-000-00000002-0"


def form(number=ACT, person="Ana Ejemplo"):
    return f"ACTA DE INFRACCION {number}\nTitular: {person}\nDominio: ZZ000ZZ\nJuzgado Demo"


def pdf(path, pages, password=None):
    with pymupdf.open() as document:
        for text in pages:
            page = document.new_page(width=490, height=260)
            if isinstance(text, Path):
                page.insert_image(page.rect, filename=str(text))
            else:
                page.insert_text((15, 35), text, fontsize=16)
        options = (
            {"encryption": pymupdf.PDF_ENCRYPT_AES_256, "user_pw": password, "owner_pw": password}
            if password
            else {}
        )
        document.save(path, **options)


class LotesIntegrales(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.workspace = Workspace(Path(directory.name).resolve())
        self.workspace.inbox.mkdir()
        self.source = self.workspace.inbox / "casos.pdf"

    def test_documentos_protegidos_vacios_y_no_admitidos(self):
        pdf(self.source, [form()], "prueba")
        (self.workspace.inbox / "vacio.pdf").touch()
        (self.workspace.inbox / "falso.jpg").write_bytes(b"no es una foto")
        pdf(self.workspace.inbox / "otro.pdf", [form(OTHER)])
        result = inventory(self.workspace, "mezcla")
        self.assertEqual(result["errores"], 3)
        self.assertEqual(result["actas"], 1)
        self.assertEqual(len(list(self.workspace.inbox.iterdir())), 4)
        self.assertFalse(self.workspace.cases.exists())

    def test_dos_titulares_y_un_aviso_ambiguo_con_el_mismo_dominio(self):
        pdf(self.source, [form(), form(OTHER, "Eva Prueba"), "NOTIFICACION\nDominio: ZZ000ZZ"])
        original = digest(self.source)
        result = inventory(self.workspace, "mixto")
        self.assertEqual(set(result["grupos"]), {ACT, OTHER})
        self.assertEqual([item["pagina"] for item in result["pendientes"]], [3])
        self.assertEqual(result["grupos"][ACT]["datos"]["titular"], ["ANA EJEMPLO"])
        self.assertEqual(result["grupos"][OTHER]["datos"]["titular"], ["EVA PRUEBA"])
        self.assertEqual(digest(self.source), original)
        self.assertFalse(self.workspace.cases.exists())
        links = {CASE: [1, 3], f"jait-demo/prueba-eva/{OTHER}": [2]}
        with self.assertRaisesRegex(ValueError, "cotejo"):
            archive(self.workspace, "mixto", self.source.name, original, links)
        reviewed = {"3": {"origen": "usuario", "motivo": "el aviso corresponde al primer expediente"}}
        archive(self.workspace, "mixto", self.source.name, original, links, confirmations=reviewed)
        resumed = inventory(self.workspace, "mixto")
        self.assertEqual(resumed["pendientes"], [])
        self.assertEqual(resumed["documentos"][0]["confirmaciones"], reviewed)
        self.assertNotIn("acta", resumed["documentos"][0]["paginas"][2]["campos"])
        self.assertEqual(len(list(self.workspace.cases.rglob("*.pdf"))), 1)

    def test_dos_titulares_para_una_misma_acta_exigen_cotejo_por_pagina(self):
        pdf(self.source, [form(), form(ACT, "Eva Prueba")])
        result = inventory(self.workspace, "conflicto")
        self.assertEqual(result["grupos"][ACT]["conflictos"], ["titular"])
        self.assertIn("titular", result["consultas"]["sin identificar"][ACT])
        with self.assertRaisesRegex(ValueError, "cotejo"):
            archive(self.workspace, "conflicto", self.source.name, digest(self.source), {CASE: [1, 2]})
        self.assertFalse(self.workspace.cases.exists())

    def test_clasificacion_por_pagina_y_continuacion(self):
        samples = [
            form(),
            f"NOTIFICACION {ACT}",
            "Acuse de recibo",
            "Matasellos",
            "Documento Nacional de Identidad",
            "Cédula de identificación",
            "Comprobante",
            "Resolución Nº 2",
            "Material indeterminado",
        ]
        pdf(self.source, samples)
        result = inventory(self.workspace, "tipos")
        pages = result["documentos"][0]["paginas"]
        self.assertEqual(
            [page["tipo"] for page in pages],
            [
                "acta",
                "notificacion",
                "acuse",
                "sobre",
                "dni",
                "cedula",
                "comprobante",
                "resolucion",
                "sin-identificar",
            ],
        )
        self.assertEqual(
            result["grupos"][ACT]["rangos"], [{"archivo": self.source.name, "desde": 1, "hasta": 2}]
        )

    def test_original_duplicado_constancia_adicional_y_reanudacion(self):
        pdf(self.source, [form()])
        checksum = digest(self.source)
        first = inventory(self.workspace, "mismo")
        self.assertEqual(first, inventory(self.workspace, "mismo"))
        entry = archive(self.workspace, "mismo", self.source.name, checksum, {CASE: [1]})
        original = self.workspace.root / entry["destino"]
        shutil.copyfile(original, self.workspace.inbox / "otra-copia.pdf")
        receipt = self.workspace.inbox / "constancia.pdf"
        pdf(receipt, [f"Constancia de presentación {ACT}"])
        result = inventory(self.workspace, "mismo")
        self.assertEqual((result["actas"], result["duplicados"]), (1, 1))
        self.assertEqual(len(result["grupos"][ACT]["paginas"]), 2)
        archive(self.workspace, "mismo", receipt.name, digest(receipt), {CASE: [1]})
        self.assertTrue((original.parent / receipt.name).exists())
        self.assertEqual(digest(original), checksum)

    def test_corte_despues_de_copiar_y_antes_de_confirmar(self):
        pdf(self.source, [form()])
        checksum = digest(self.source)
        inventory(self.workspace, "corte")
        target = self.workspace.cases / CASE / self.source.name
        target.parent.mkdir(parents=True)
        shutil.copyfile(self.source, target)
        resumed = inventory(self.workspace, "corte")
        self.assertEqual(resumed["actas"], 1)
        archived = archive(self.workspace, "corte", self.source.name, checksum, {CASE: [1]})
        self.assertEqual(self.workspace.root / archived["destino"], target)
        self.assertEqual(len(list(self.workspace.cases.rglob("*.pdf"))), 1)
        self.assertEqual(digest(target), checksum)

    def test_colision_y_ruta_larga(self):
        pdf(self.source, [form()])
        conflicting = self.workspace.cases / CASE / self.source.name
        conflicting.parent.mkdir(parents=True)
        conflicting.write_bytes(b"anterior")
        inventory(self.workspace, "colision")
        with self.assertRaisesRegex(ValueError, "diferente"):
            archive(self.workspace, "colision", self.source.name, digest(self.source), {CASE: [1]})
        self.assertEqual(conflicting.read_bytes(), b"anterior")
        renamed = self.source.rename(self.source.with_name("informe-" + "largo" * 15 + ".pdf"))
        inventory(self.workspace, "largo")
        saved = archive(self.workspace, "largo", renamed.name, digest(renamed), {CASE: [1]})
        self.assertLessEqual(len(saved["destino"]), 100)
        self.assertEqual(digest(self.workspace.root / saved["destino"]), saved["sha256"])

    @unittest.skipUnless(
        shutil.which("tesseract") and (TESSDATA / "spa.traineddata").is_file(), "OCR en español"
    )
    def test_pdf_mixto_y_foto_jpeg_girada_con_identificador_ambiguo(self):
        pdf(self.source, [form(), form("00-000-00000??2-0")])
        with pymupdf.open(self.source) as document:
            for page, name, angle in zip(document, ("texto.png", "duda.jpg"), (4, 90)):
                bitmap = page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5))
                image = Image.frombytes("RGB", (bitmap.width, bitmap.height), bitmap.samples)
                image.rotate(angle, expand=True, fillcolor="white").save(self.workspace.inbox / name)
        jpeg = self.workspace.inbox / "duda.jpg"
        original = digest(jpeg)
        inspected = inspect_document(jpeg)
        self.assertEqual(inspected["formato"], "jpeg")
        self.assertTrue(inspected["paginas"][0]["pendiente"])
        self.assertEqual(digest(jpeg), original)
        pdf(self.source, [form(), self.workspace.inbox / "texto.png"])
        before = digest(self.source)
        first, second = inspect_document(self.source)["paginas"]
        self.assertEqual((first["metodo"], second["metodo"]), ("texto", "ocr"))
        self.assertEqual(second["campos"]["acta"][0]["valor"], ACT)
        self.assertAlmostEqual(second["giro"], -4, delta=1)
        self.assertEqual(second["lectura"]["acta"], "dudoso")
        self.assertEqual(first["lectura"]["acta"], "leido")
        self.assertEqual(first["lectura"]["fecha_hecho"], "ausente")
        self.assertEqual(digest(self.source), before)
