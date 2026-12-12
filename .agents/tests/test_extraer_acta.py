"""Tests de la extracción de actas en PDF (texto, metadatos, páginas, imágenes y ampliación de regiones)."""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from soporte import load_script
from motor.storage import digest

try:
    extraer_acta = load_script(".agents/skills/analizar-acta/scripts/extraer_acta.py", "extraer_acta")
    pymupdf = extraer_acta.pymupdf
except SystemExit:  # Sin el entorno .venv el script sale con un mensaje de instalación.
    extraer_acta = None

ACTA_TEXT = "ACTA DE INFRACCION 123-123-000489024-3"
IMAGE_WIDTH, IMAGE_HEIGHT = 200, 100
# Mitad izquierda roja y mitad derecha azul, para comprobar que se recorta la región pedida en píxeles.
RED, BLUE = (255, 0, 0), (0, 0, 255)


def quiet(function, *arguments):
    with contextlib.redirect_stdout(io.StringIO()):
        return function(*arguments)


@unittest.skipUnless(extraer_acta, "falta el entorno .venv (PyMuPDF)")
class ExtractActaTest(unittest.TestCase):
    def setUp(self):
        # En Windows, PyMuPDF puede retener el archivo de un PDF que no pudo abrir: no se falla por la limpieza.
        directory = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.image_path = self.directory / "foto.png"
        image = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, IMAGE_WIDTH, IMAGE_HEIGHT), False)
        image.set_rect(pymupdf.IRect(0, 0, IMAGE_WIDTH // 2, IMAGE_HEIGHT), RED)
        image.set_rect(pymupdf.IRect(IMAGE_WIDTH // 2, 0, IMAGE_WIDTH, IMAGE_HEIGHT), BLUE)
        image.save(self.image_path)

        self.pdf_path = self.directory / "acta.pdf"
        document = pymupdf.open()
        page = document.new_page()
        page.insert_text((72, 72), ACTA_TEXT)
        page.insert_image(pymupdf.Rect(72, 100, 272, 200), filename=str(self.image_path))
        document.new_page().insert_text((72, 72), "NOTIFICACION")
        document.set_metadata({"creator": "Sistema de prueba"})
        document.save(self.pdf_path)
        document.close()

    def test_extracts_text_metadata_pages_and_images(self):
        output = self.directory / "salida"
        quiet(extraer_acta.extract_acta, self.pdf_path, output)
        text = (output / "texto.txt").read_text(encoding="utf-8")
        self.assertIn("===== Página 1 =====", text)
        self.assertIn(ACTA_TEXT, text)
        self.assertIn("NOTIFICACION", text)
        metadata = json.loads((output / "metadatos.json").read_text(encoding="utf-8"))
        self.assertEqual(metadata["paginas"], 2)
        self.assertEqual(metadata["creator"], "Sistema de prueba")
        self.assertTrue((output / "pagina-1.png").is_file())
        self.assertTrue((output / "pagina-2.png").is_file())
        embedded = pymupdf.Pixmap(str(output / "imagen-1-1.png"))
        self.assertEqual((embedded.width, embedded.height), (IMAGE_WIDTH, IMAGE_HEIGHT))

    def test_acta_y_notificacion_conservan_autoridades_distintas_en_sus_paginas(self):
        from acta_sintetica import generate_fixture

        source = self.directory / "acta con aviso.pdf"
        output = self.directory / "lectura privada"
        generate_fixture(source, conflict=True)
        checksum = digest(source)
        quiet(extraer_acta.extract_acta, source, output)
        first, second = (output / "texto.txt").read_text(encoding="utf-8").split("===== Página 2 =====")
        self.assertIn("Juzgado Administrativo de Infracciones", first)
        self.assertNotIn("Juzgado Municipal", first)
        self.assertIn("Juzgado Municipal de Faltas", second)
        self.assertNotIn("Juzgado Administrativo", second)
        for page in (first, second):
            self.assertIn("00-000-00000001-0", page)
        self.assertEqual(digest(source), checksum)
        self.assertEqual(len(list(output.glob("pagina-*.png"))), 2)

    def test_unreadable_pdf_fails_with_clear_message(self):
        broken = self.directory / "roto.pdf"
        broken.write_text("no es un PDF", encoding="utf-8")
        with self.assertRaises(SystemExit) as raised:
            quiet(extraer_acta.extract_acta, broken, self.directory / "salida")
        self.assertIn("no se pudo abrir el PDF", str(raised.exception))

    def run_extractor(self, *arguments, success=True, python_options=()):
        scratch = self.directory / "temporal"
        scratch.mkdir(exist_ok=True)
        result = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", *python_options, extraer_acta.__file__, *map(str, arguments)],
            env={**os.environ, "TMPDIR": str(scratch), "TMP": str(scratch), "TEMP": str(scratch)},
            text=True, encoding="utf-8", capture_output=True, timeout=30,
        )
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return scratch

    def test_finalizar_retira_la_lectura_y_el_zoom_sin_tocar_el_pdf(self):
        original = digest(self.pdf_path)
        scratch = self.run_extractor("extraer", self.pdf_path)
        [folder] = scratch.glob("acta_*")
        self.assertIn(ACTA_TEXT, (folder / "texto.txt").read_text(encoding="utf-8"))
        self.run_extractor("ampliar", folder / "imagen-1-1.png", 0, 0, 40, 40)
        self.assertTrue((folder / "imagen-1-1-ampliada.png").is_file())
        self.run_extractor("finalizar", folder)
        self.assertEqual(list(scratch.iterdir()), [])
        self.assertEqual(digest(self.pdf_path), original)

    def test_una_extraccion_fallida_no_deja_archivos_ni_directorios(self):
        damaged = self.directory / "error.pdf"
        damaged.write_text("archivo dañado", encoding="utf-8")
        scratch = self.run_extractor("extraer", damaged, success=False)
        self.assertEqual(list(scratch.iterdir()), [])
        self.assertEqual(damaged.read_text(encoding="utf-8"), "archivo dañado")

    def interrupt_enlargement(self, *, regenerate=False):
        # El intérprete hijo interrumpe el reemplazo real del inventario después de publicar el PNG.
        script = """
import runpy
import sys
from pathlib import Path
sys.argv = sys.argv[1:]
folder = Path(sys.argv[2]).resolve().parent
published = False
def interrupt(event, arguments):
    global published
    if event == "os.rename":
        destination = Path(arguments[1])
        if destination == folder / "pagina-1-ampliada.png":
            published = True
        elif published and destination == folder / ".lectura.json":
            raise KeyboardInterrupt
sys.addaudithook(interrupt)
runpy.run_path(sys.argv[0], run_name="__main__")
"""
        scratch = self.run_extractor("extraer", self.pdf_path)
        [folder] = scratch.glob("acta_*")
        image = folder / "pagina-1.png"
        if regenerate:
            self.run_extractor("ampliar", image, 0, 0, 6, 6)
        self.run_extractor("ampliar", image, 0, 0, 4, 4, success=False, python_options=("-c", script))
        enlarged = folder / "pagina-1-ampliada.png"
        self.assertEqual(pymupdf.Pixmap(str(enlarged)).width, 8)
        return enlarged

    def test_finalizar_una_ampliacion_interrumpida_al_confirmar_el_inventario(self):
        enlarged = self.interrupt_enlargement()
        folder = enlarged.parent
        self.run_extractor("finalizar", folder)
        self.assertEqual(list(folder.parent.iterdir()), [])

    def test_reintentar_una_ampliacion_interrumpida_al_reemplazar_otra(self):
        enlarged = self.interrupt_enlargement(regenerate=True)
        folder = enlarged.parent
        self.run_extractor("ampliar", folder / "pagina-1.png", 0, 0, 8, 8)
        self.assertEqual(pymupdf.Pixmap(str(enlarged)).width, 16)
        self.run_extractor("finalizar", folder)
        self.assertEqual(list(folder.parent.iterdir()), [])

    def test_ampliacion_interrumpida_no_autoriza_otras_imagenes_ni_ediciones(self):
        enlarged = self.interrupt_enlargement()
        folder = enlarged.parent
        foreign = folder / "pagina-2-ampliada.png"
        foreign.write_bytes(enlarged.read_bytes())
        self.run_extractor("finalizar", folder, success=False)
        self.assertEqual(foreign.read_bytes(), enlarged.read_bytes())
        foreign.unlink()
        enlarged.write_bytes(b"cambio")
        self.run_extractor("finalizar", folder, success=False)
        self.assertEqual(enlarged.read_bytes(), b"cambio")
        self.assertTrue((folder / "texto.txt").exists())

    def test_cancelar_una_lectura_parcial_la_descarta_sin_publicarla(self):
        from motor.extractions import extraction_directory

        with self.assertRaises(KeyboardInterrupt):
            with extraction_directory() as (working, final):
                (working / "texto.txt").write_text("lectura parcial", encoding="utf-8")
                raise KeyboardInterrupt()
        self.assertFalse(working.parent.exists())
        self.assertFalse(final.exists())

    def test_reintento_despues_de_un_cierre_parcial(self):
        scratch = self.run_extractor("extraer", self.pdf_path)
        [folder] = scratch.glob("acta_*")
        (folder / "texto.txt").unlink()
        self.run_extractor("finalizar", folder)
        self.assertEqual(list(scratch.iterdir()), [])
        self.assertTrue(self.pdf_path.exists())

    @unittest.skipIf(os.name == "nt", "La creación de enlaces en Windows requiere permisos específicos")
    def test_finalizar_no_sigue_enlaces_ni_borra_los_otros_archivos(self):
        scratch = self.run_extractor("extraer", self.pdf_path)
        [folder] = scratch.glob("acta_*")
        saved = self.directory / "original.txt"
        (folder / "texto.txt").rename(saved)
        (folder / "texto.txt").symlink_to(saved)
        self.run_extractor("finalizar", folder, success=False)
        self.assertIn(ACTA_TEXT, saved.read_text(encoding="utf-8"))
        self.assertTrue((folder / "pagina-1.png").is_file())

    def test_salida_elegida_archivos_agregados_y_ediciones_quedan_protegidos(self):
        chosen = self.directory / "acta_elegida"
        self.run_extractor("extraer", self.pdf_path, "--salida", chosen)
        self.run_extractor("finalizar", chosen, success=False)
        self.assertTrue((chosen / "texto.txt").exists())
        scratch = self.run_extractor("extraer", self.pdf_path)
        [folder] = scratch.glob("acta_*")
        personal = folder / "nota.md"
        personal.write_text("Conservar", encoding="utf-8")
        self.run_extractor("finalizar", folder, success=False)
        self.assertTrue((folder / "pagina-1.png").is_file())
        self.assertEqual(personal.read_text(encoding="utf-8"), "Conservar")
        personal.rename(self.directory / "nota.md")
        (folder / "texto.txt").write_text("Cambio", encoding="utf-8")
        self.run_extractor("finalizar", folder, success=False)
        self.assertEqual((folder / "texto.txt").read_text(encoding="utf-8"), "Cambio")
        self.assertTrue((folder / "pagina-1.png").exists())

    def test_zoom_uses_pixel_coordinates_of_the_original_image(self):
        output = self.directory / "ampliada.png"
        quiet(extraer_acta.zoom_region, self.image_path, (IMAGE_WIDTH // 2, 0, IMAGE_WIDTH, IMAGE_HEIGHT // 2), 2.0, output)
        zoomed = pymupdf.Pixmap(str(output))
        self.assertAlmostEqual(zoomed.width, IMAGE_WIDTH, delta=2)
        self.assertAlmostEqual(zoomed.height, IMAGE_HEIGHT, delta=2)
        self.assertEqual(tuple(zoomed.pixel(zoomed.width // 2, zoomed.height // 2))[:3], BLUE)

    def test_region_outside_the_image_is_rejected(self):
        with self.assertRaises(SystemExit) as raised:
            quiet(extraer_acta.zoom_region, self.image_path, (0, 0, IMAGE_WIDTH + 50, IMAGE_HEIGHT), 2.0, self.directory / "x.png")
        self.assertIn(f"{IMAGE_WIDTH}x{IMAGE_HEIGHT}", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
