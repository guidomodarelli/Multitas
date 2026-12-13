"""Pruebas del único artefacto entregable, en perfiles descartables."""
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from zipfile import ZipFile

from soporte import load_script, require_modules

require_modules("cryptography", "pymupdf", "docx", "markdown", "PIL")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature
from motor.locking import BusyError, exclusive
from motor.storage import digest

project = load_script(".agents/distribucion/proyecto.py", "proyecto_zip")


preflight = load_script(".agents/distribucion/verificar_zip.py", "control_zip")


class WindowsPdfTest(unittest.TestCase):
    def test_rejects_untrusted_library_without_touching_the_reader(self):
        library = load_script(".agents/distribucion/cliente/biblioteca_windows.py", "biblioteca_windows")
        with tempfile.TemporaryDirectory() as folder:
            environment = Path(folder).resolve()
            reader = environment / "Lib/site-packages/pymupdf"
            reader.mkdir(parents=True)
            source = environment / library.LIBRARY
            destination = reader / library.LIBRARY
            source.write_bytes(b"descarga alterada")
            with self.assertRaisesRegex(ValueError, "verificada"):
                library.prepare(environment)
            self.assertFalse(destination.exists())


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

    def test_before_extraction_rejects_wrong_hash_key_module_and_resource(self):
        key = self.key.public_key().public_bytes_raw()
        info = json.loads((self.program / ".agents/proyecto.json").read_bytes())

        def verify(archive, expected, trusted=key, modules=info["modulos"]):
            return preflight.verify_zip(archive, expected, trusted, info["motor"], modules)

        original = digest(self.archive)
        self.assertEqual(verify(self.archive, original), info)
        with self.assertRaisesRegex(ValueError, "huella externa"):
            verify(self.archive, "0" * 64)
        with self.assertRaises(InvalidSignature):
            verify(self.archive, original, Ed25519PrivateKey.generate().public_key().public_bytes_raw())
        with self.assertRaisesRegex(ValueError, "incompatibles"):
            verify(self.archive, original, modules={"ar-b": "0.0.0"})
        modified = self.root / "cambio.zip"
        with ZipFile(self.archive) as source, ZipFile(modified, "x") as target:
            for entry in source.infolist():
                content = source.read(entry)
                if entry.filename.endswith("/AGENTS.md"):
                    content += b"cambio"
                target.writestr(entry, content)
        with self.assertRaisesRegex(ValueError, "contenido"):
            verify(modified, digest(modified))
        with ZipFile(modified, "a") as target:
            target.writestr(self.program.name + "/ajeno.py", "raise SystemExit(1)")
        with self.assertRaises(ValueError):
            verify(modified, digest(modified))

    def test_second_preparation_cannot_start_download_or_create_environment(self):
        if os.name == "nt":
            command = ["cmd.exe", "/d", "/c", r".agents\scripts\preparar.cmd"]
        else:
            command = ["bash", ".agents/scripts/preparar.sh"]
        with exclusive(self.program / ".preparacion.lock"):
            attempt = subprocess.run(
                command, cwd=self.program, capture_output=True, timeout=20,
                env=dict(os.environ, HOME=str(self.profile), USERPROFILE=str(self.profile)),
            )
        self.assertNotEqual(attempt.returncode, 0)
        self.assertIn(b"otra prepara", attempt.stderr.lower())
        self.assertFalse((self.program / ".venv").exists())
        self.assertFalse((self.profile / ".margen").exists())

    @unittest.skipUnless(sys.platform == "linux" and shutil.which("flock") and shutil.which("sha256sum"),
                         "Entorno mínimo de Linux con util-linux y coreutils")
    def test_preparation_without_perl_still_respects_existing_lock(self):
        tools = self.root / "herramientas"
        tools.mkdir()
        for name in ("dirname", "flock", "sha256sum", "uname", "mktemp", "rm", "df", "awk"):
            (tools / name).symlink_to(shutil.which(name))
        with exclusive(self.program / ".preparacion.lock"):
            attempt = subprocess.run(
                [shutil.which("bash"), ".agents/scripts/preparar.sh"], cwd=self.program,
                env=dict(os.environ, PATH=str(tools)), capture_output=True, timeout=10,
            )
        self.assertNotEqual(attempt.returncode, 0)
        self.assertIn(b"otra prepara", attempt.stderr.lower())
        self.assertFalse((self.program / ".venv").exists())

    def test_diagnostic_waits_for_active_writer_and_does_not_remove_lock(self):
        self.prepare(self.program)
        root = self.profile / ".margen"
        lock = root / "datos/.privado/escritura.lock"
        original = lock.stat()
        with exclusive(lock):
            process = subprocess.Popen(
                [sys.executable, "-B", ".agents/scripts/comprobar.py"],
                cwd=self.program, env=dict(os.environ, HOME=str(self.profile), USERPROFILE=str(self.profile)),
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            self.addCleanup(self.stop_process, process)
            deadline = time.monotonic() + 20
            while time.monotonic() < deadline and process.poll() is None:
                try:
                    with exclusive(root / "preparacion.lock"):
                        pass
                except BusyError:
                    break
                time.sleep(0.05)
            else:
                self.fail("El diagnóstico no esperó el bloqueo de escritura.")
            time.sleep(0.25)
            self.assertIsNone(process.poll())
        output, errors = process.communicate(timeout=20)
        self.assertEqual(process.returncode, 0, errors)
        self.assertEqual(json.loads(output)["actas"], 1)
        self.assertTrue(os.path.samestat(original, lock.stat()))

    @staticmethod
    def stop_process(process):
        if process.poll() is None:
            process.kill()
        process.communicate()

    def test_detects_previous_installation_without_importing_or_modifying_it(self):
        base = self.profile / ("Library/Application Support" if sys.platform == "darwin" else ".local/share")
        if os.name == "nt":
            base = self.profile / "AppData/Local"
        previous = base / "Margen/configuracion.json"
        previous.parent.mkdir(parents=True)
        previous.write_bytes(b"original")
        environment = dict(os.environ, HOME=str(self.profile), USERPROFILE=str(self.profile), LOCALAPPDATA=str(base))
        result = subprocess.check_output(
            [sys.executable, "-B", ".agents/scripts/comprobar.py"], cwd=self.program, env=environment, timeout=40,
        )
        info = json.loads(result)
        self.assertTrue(info["instalacion_anterior"])
        self.assertIsNone(info["ultima_consulta"])
        self.assertEqual(previous.read_bytes(), b"original")
        self.assertNotIn(str(self.profile), result.decode())
        self.assertFalse(any((self.profile / ".margen/datos/juzgados").iterdir()))

    def test_only_clean_project_without_application_or_development_files(self):
        files = {path.relative_to(self.program).as_posix() for path in self.program.rglob("*") if path.is_file()}
        self.assertTrue({"AGENTS.md", "CLAUDE.md", "EMPEZA-ACA.md"} <= files)
        for name in files:
            self.assertNotIn(name.split("/")[0], {".git", ".github", "runtime", ".privado", "juzgados", ".venv"})
            self.assertFalse(name.endswith((".exe", ".dll", ".go", ".margen", ".docx", ".key", ".ps1")))
            self.assertFalse(name.endswith(".pdf") and not name.startswith("guias/"))
            self.assertFalse(name.startswith((".agents/hooks/", ".agents/escritorio/", ".agents/tests/")))
        self.assertNotIn(".agents/scripts/escritorio.py", files)
        second = project.build_project(self.root / "repeticion", self.key)
        self.assertEqual(digest(self.archive), digest(second))

    def test_territorial_modules_work_after_extraction_without_the_repository(self):
        """Los dos módulos, sus registros y el rechazo de un municipio inventado viajan en el ZIP."""
        script = (
            "import json, sys; sys.path.insert(0, '.agents/scripts');"
            "from motor.territories import catalog, coverage;"
            "modules = catalog();"
            "print(json.dumps({'modulos': {key: value['version'] for key, value in modules.items()},"
            "'partidos': len(modules['ar-b']['_partidos']['partidos']),"
            "'inventado': coverage(modules, 'ar-b', 'faltas', 'velocidad', 'Municipio inventado').available,"
            "'caba': coverage(modules, 'ar-c', 'uacf', 'estacionamiento', '', 'audiencia', 'uacf-caba').available}))"
        )
        result = subprocess.run(
            [sys.executable, "-I", "-c", script], cwd=self.program, capture_output=True, text=True, check=True
        )
        data = json.loads(result.stdout)
        self.assertEqual(data, {"modulos": {"ar-b": "1.1.0", "ar-c": "0.1.0"}, "partidos": 135, "inventado": False, "caba": True})
        self.assertTrue((self.program / ".agents/docs/cobertura.md").is_file())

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
