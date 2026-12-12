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
            self.assertFalse(name.endswith((".pdf", ".exe", ".dll", ".go", ".margen", ".docx", ".key")))
            self.assertFalse(name.startswith((".agents/hooks/", ".agents/escritorio/", ".agents/tests/")))
        self.assertNotIn(".agents/scripts/escritorio.py", files)
        second = project.build_project(self.root / "repeticion", self.key)
        self.assertEqual(digest(self.archive), digest(second))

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
