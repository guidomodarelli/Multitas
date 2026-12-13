"""Pruebas del único artefacto entregable, en perfiles descartables."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from soporte import load_script, require_modules

require_modules("cryptography", "pymupdf", "docx", "markdown", "PIL")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from motor.storage import digest

project = load_script(".agents/distribucion/proyecto.py", "proyecto_zip")


class ProjectZipTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.profile = self.root / "Perfil de prueba"
        self.profile.mkdir()
        self.key = Ed25519PrivateKey.generate()
        self.archive = project.build_project(self.root, self.key)
        self.program = self.extract("Proyecto con espacios")

    def extract(self, folder):
        target = self.root / folder
        with ZipFile(self.archive) as archive:
            archive.extractall(target)
        [program] = target.iterdir()
        return program

    def prepare(self, folder, success=True):
        result = subprocess.run(
            [sys.executable, "-B", ".agents/scripts/comprobar.py"],
            env=dict(os.environ, HOME=str(self.profile), USERPROFILE=str(self.profile)),
            cwd=folder, capture_output=True, text=True, timeout=40,
        )
        self.assertEqual(result.returncode, 0 if success else 1, result.stderr)
        if success:
            self.assertEqual(json.loads(result.stdout)["actas"], 1)

    def test_only_clean_project_without_application_or_development_files(self):
        files = {path.relative_to(self.program).as_posix() for path in self.program.rglob("*") if path.is_file()}
        self.assertTrue({"AGENTS.md", "CLAUDE.md", "EMPEZA-ACA.md"} <= files)
        for name in files:
            self.assertNotIn(name.split("/")[0], {".git", ".github", "runtime", ".privado", "juzgados", ".venv"})
            self.assertFalse(name.endswith((".exe", ".dll", ".go", ".margen", ".docx", ".key")))
            self.assertFalse(name.endswith(".pdf") and not name.startswith("guias/"))
            self.assertFalse(name.startswith((".agents/hooks/", ".agents/escritorio/", ".agents/tests/")))
        self.assertNotIn(".agents/scripts/escritorio.py", files)
        second = project.build_project(self.root / "repeticion", self.key)
        self.assertEqual(digest(self.archive), digest(second))

    def test_customer_guides_ship_as_readable_pdfs_with_verification_date(self):
        import pymupdf

        guides = {
            "guias/que-hago-con-una-multa.pdf": "Me llegó una multa en la Provincia de Buenos Aires: qué hago",
            "guias/que-revisar-en-tu-acta.pdf": "Qué revisar en tu acta",
            "guias/guia-de-fotomultas.pdf": "Guía de fotomultas",
        }
        shipped = {path.relative_to(self.program).as_posix() for path in (self.program / "guias").iterdir()}
        self.assertEqual(set(guides), shipped)
        for name, title in guides.items():
            with pymupdf.open(self.program / name) as document:
                text = "\n".join(page.get_text() for page in document)
                self.assertGreater(document.page_count, 1)
                self.assertIn(title, document[0].get_text())
                self.assertIn("12/12/2026", text)
                self.assertIn("no es asesoramiento legal", text.replace("\n", " ").lower())
                self.assertTrue(any(page.get_links() for page in document))
                self.assertNotRegex(text, r"\d{2,3}-\d{3}-\d{6,}-\d")
        self.assertIn("guias/", (self.program / "EMPEZA-ACA.md").read_text(encoding="utf-8"))

    def test_reopen_from_fresh_copy_preserves_files_and_missing_storage_is_not_recreated(self):
        self.prepare(self.program)
        data = self.profile / ".margen/datos"
        original = data / "juzgados/prueba.pdf"
        original.write_bytes(b"original")
        other = self.extract("Otra copia")
        self.prepare(other)
        self.assertEqual(original.read_bytes(), b"original")
        data.rename(data.with_name("desconectado"))
        self.prepare(other, False)
        self.assertFalse(data.exists())

    def test_restore_requires_confirmation_and_checks_contents_even_if_original_is_offline(self):
        from motor.backups import backup, restore
        from motor.storage import Workspace

        self.prepare(self.program)
        data = self.profile / ".margen/datos"
        (data / "juzgados/original.pdf").write_bytes(b"ensayo")
        archive = self.root / "respaldo"
        destination = self.root / "recuperado"
        password = "prueba-descartable"
        backup(Workspace(data), archive, password)
        restore(archive, destination, password, program=self.program)
        data.rename(self.root / "desconectado")

        def activate(*args):
            return subprocess.run(
                [sys.executable, "-B", ".agents/scripts/asistente.py", "usar-restauracion", destination, *args],
                env=dict(os.environ, HOME=str(self.profile), USERPROFILE=str(self.profile)),
                cwd=self.program, capture_output=True, timeout=30,
            ).returncode

        self.assertNotEqual(activate(), 0)
        restored = destination / "juzgados/original.pdf"
        restored.write_bytes(b"cambio")
        self.assertNotEqual(activate("--confirmado"), 0)
        restored.write_bytes(b"ensayo")
        self.assertEqual(activate("--confirmado"), 0)
        self.assertFalse(data.exists())
        self.prepare(self.program)
        self.assertFalse(data.exists())

    def test_tampering_stops_before_data_creation(self):
        (self.program / "AGENTS.md").write_text("alterado", encoding="utf-8")
        self.prepare(self.program, False)
        self.assertFalse((self.profile / ".margen").exists())
        other = self.extract("otra")
        (other / ".agents/firma.ed25519").write_bytes(bytes(64))
        self.prepare(other, False)
        self.assertFalse((self.profile / ".margen").exists())


if __name__ == "__main__":
    unittest.main()
