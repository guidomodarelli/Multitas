"""Integridad, aislamiento y recuperación con llaves de ensayo desechables."""

import base64
import io
import tempfile
import unittest
from pathlib import Path

from soporte import require_modules

require_modules("cryptography")
from zipfile import ZipFile

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from soporte import load_script
from motor.backups import backup, inventory, restore
from motor.locking import exclusive
from motor.release import (
    CONFIG,
    PLATFORM,
    RUNTIME_PATH,
    SIGNATURE,
    Installation,
    download,
    unpack,
    verify_bulletin,
    verify_installed,
)
from motor.storage import Workspace, digest, write_json

compiler = load_script(".agents/distribucion/compilar.py", "compilar")


class TestRelease(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.key = Ed25519PrivateKey.generate()
        self.public = base64.b64encode(self.key.public_key().public_bytes_raw()).decode()
        self.package = self.root / "prueba.margen"
        self.destination = self.root / "version"
        self.destination.mkdir()
        self.runtime = [(RUNTIME_PATH[PLATFORM], b"sin interprete ejecutable")]
        compiler.build(self.package, "1.8.0", PLATFORM, self.key, self.runtime)

    def test_only_approved_and_unchanged_program_files(self):
        source = self.root / "clon"
        for name, data in compiler.approved_files():
            if name == "AGENTS.md":
                name = ".agents/distribucion/instrucciones.md"
            if name == ".agents/rules/entorno.md":
                name = ".agents/distribucion/entorno-cliente.md"
            path = source / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(data)
        for name in [
            "juzgados/acta.pdf",
            ".git/config",
            ".env",
            ".agents/materiales/plantilla.docx",
            ".privado/clave",
        ]:
            path = source / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text("señuelo", encoding="utf-8")
        alternate = self.root / "externo.margen"
        compiler.build(alternate, "1.8.0", PLATFORM, self.key, self.runtime, source)
        data = unpack(alternate, self.destination, self.public)
        self.assertEqual(data["modulos"], {"ar-b": "1.0.0"})
        self.assertFalse((self.destination / "juzgados").exists())
        self.assertFalse((self.destination / ".git").exists())
        self.assertFalse(
            any(
                "señuelo".encode() in path.read_bytes()
                for path in self.destination.rglob("*")
                if path.is_file()
            )
        )
        (self.destination / "AGENTS.md").write_bytes(b"cambio")
        with self.assertRaisesRegex(ValueError, "cambios"):
            verify_installed(self.destination, self.public)
        (source / ".agents/novedades.md").write_text("señuelo", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "huella"):
            list(compiler.approved_files(source))

    def test_untrusted_signed_or_modified_files_rejected(self):
        for target in (SIGNATURE, "AGENTS.md", "ajeno"):
            package = self.root / ("alterado-" + target)
            with ZipFile(self.package) as original, ZipFile(package, "w") as output:
                for name in original.namelist():
                    content = original.read(name)
                    output.writestr(name, b"0" * len(content) if name == target else content)
                if target == "ajeno":
                    output.writestr("desconocido", "ejemplo")
            with tempfile.TemporaryDirectory() as directory, self.assertRaises(ValueError):
                unpack(package, Path(directory), self.public)

    def test_failed_boot_and_concurrent_writes_never_activate(self):
        install = Installation(self.root / "instalacion", self.public)
        with exclusive(install.space.private / "escritura.lock"):
            with self.assertRaisesRegex(RuntimeError, "Otra operación"):
                install.install(self.package)
        with self.assertRaises((ValueError, OSError)):
            install.install(self.package)
        self.assertIsNone(install.active)

    def test_recovery_without_the_original_drive_locks_and_verifies_the_destination(self):
        install = Installation(self.root / "instalacion", self.public)
        original = Workspace(self.root / "unidad" / "archivo")
        original.cases.mkdir(parents=True)
        (original.cases / "ejemplo.txt").write_bytes(b"Ejercicio ficticio")
        settings = {"activa": "1.8.0", "datos": str(original.root), "clave_publica": self.public}
        write_json(install.root / CONFIG, settings)
        password = "contraseña de pruebas sintéticas"
        archive = self.root / "prueba.copia"
        expected = inventory(original)
        backup(original, archive, password)
        restored = Workspace(self.root / "recuperación")
        restore(archive, restored.root, password)
        with (
            exclusive(original.private / "escritura.lock"),
            self.assertRaisesRegex(RuntimeError, "Otra operación"),
        ):
            install.use_restored(restored.root)
        original.root.parent.rename(self.root / "desconectada")
        with self.assertRaisesRegex(ValueError, "inaccesibles"):
            _ = install.space
        with (
            exclusive(restored.private / "escritura.lock"),
            self.assertRaisesRegex(RuntimeError, "Otra operación"),
        ):
            install.use_restored(restored.root)
        self.assertEqual(install.settings, settings)
        unverified = Workspace(self.root / "sin-verificar")
        unverified.cases.mkdir(parents=True)
        unverified.private.mkdir()
        with self.assertRaisesRegex(ValueError, "verificá"):
            install.use_restored(unverified.root)
        self.assertEqual(install.settings, settings)
        restored.inbox.write_text("No es una carpeta", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "carpeta"):
            install.use_restored(restored.root)
        restored.inbox.unlink()
        self.assertEqual(install.settings, settings)
        install.use_restored(restored.root)
        self.assertEqual(
            install.settings, dict(settings, datos=str(restored.root), datos_anteriores=str(original.root))
        )
        self.assertEqual(inventory(install.space), expected)
        self.assertFalse(original.root.parent.exists())
        with self.assertRaisesRegex(ValueError, "activa"):
            install.use_restored(restored.root)
        self.assertEqual(install.settings["datos_anteriores"], str(original.root))

    def test_signed_channel_and_recovery(self):
        expected = digest(self.package)
        bulletin = dict(version="1.8.0", plataforma=PLATFORM, instalador=expected, paquete=expected)
        bulletin["firma"] = base64.b64encode(self.key.sign(compiler.canonical(bulletin))).decode()
        self.assertEqual(verify_bulletin(bulletin, self.public), bulletin)
        with self.assertRaises(ValueError):
            verify_bulletin(dict(bulletin, version="2.1.0"), self.public)
        output = self.root / "descarga.margen"
        url = "https://descarga.invalid/paquete"

        def disconnected(request, timeout):
            raise OSError("sin red")

        with self.assertRaisesRegex(ValueError, "interrumpió"):
            download(url, output, expected, disconnected)
        payload = self.package.read_bytes()
        output.with_suffix(".parcial").write_bytes(payload[:25])

        class Response(io.BytesIO):
            status = 206
            headers = {"Content-Range": f"bytes 25-{len(payload) - 1}/{len(payload)}"}

            def geturl(self):
                return url

        def resume(request, timeout):
            self.assertEqual(request.headers["Range"], "bytes=25-")
            return Response(payload[25:])

        download(url, output, expected, resume)
        self.assertEqual(digest(output), expected)

    def test_retomar_tras_corte_real_de_lectura_con_longitud_incompleta(self):
        payload = self.package.read_bytes()
        destination = self.root / "paquete.margen"
        url = "https://descargas.invalid/prueba"

        class Part(io.BytesIO):
            def geturl(self):
                return url

        def interrupted(request, timeout):
            response = Part(payload[:125])
            response.status = 200
            response.headers = {"Content-Length": str(len(payload))}
            return response

        def remaining(request, timeout):
            self.assertEqual(request.headers["Range"], "bytes=125-")
            response = Part(payload[125:])
            response.status = 206
            response.headers = {
                "Content-Length": str(len(payload) - 125),
                "Content-Range": f"bytes 125-{len(payload) - 1}/{len(payload)}",
            }
            return response

        with self.assertRaisesRegex(ValueError, "interrumpió"):
            download(url, destination, digest(self.package), interrupted)
        self.assertFalse(destination.exists())
        self.assertEqual(destination.with_suffix(".parcial").stat().st_size, 125)
        download(url, destination, digest(self.package), remaining)
        self.assertEqual(digest(destination), digest(self.package))

    def test_interrupcion_anterior_no_bloquea_el_retiro_ni_borra_temporales_ajenos(self):
        installation = Installation(self.root / "equipo", self.public)
        previous = installation.root / "versiones" / "1.8.0"
        previous.mkdir(parents=True)
        unpack(self.package, previous, self.public)
        original = installation.space.cases / "acta.pdf"
        original.parent.mkdir(parents=True)
        original.write_bytes(b"archivo privado")
        write_json(installation.root / CONFIG, {"activa": "1.8.0"})
        abandoned = previous.parent / "tmpx_abc123" / "programa"
        abandoned.mkdir(parents=True)
        temporary = abandoned / "pendiente.txt"
        temporary.write_bytes(b"sin clasificar")
        installation.uninstall()
        self.assertFalse(previous.exists())
        self.assertIsNone(installation.active)
        self.assertEqual(original.read_bytes(), b"archivo privado")
        self.assertEqual(temporary.read_bytes(), b"sin clasificar")

    def test_el_retiro_sigue_rechazando_carpetas_ajenas(self):
        installation = Installation(self.root / "equipo", self.public)
        folder = installation.root / "versiones" / "tmpx_abc123"
        folder.mkdir(parents=True)
        file = folder / "privado.txt"
        file.write_bytes(b"conservar")
        with self.assertRaisesRegex(ValueError, "no reconocido"):
            installation.uninstall()
        self.assertTrue(file.is_file())

    def test_cancelar_y_retomar_no_altera_la_configuracion_vigente(self):
        from motor.release import InstallAttempt

        install = Installation(self.root / "proyecto", self.public)
        configuration = install.root / CONFIG
        original = {"activa": "1.0.0", "clave_publica": self.public}
        write_json(configuration, original)
        before = configuration.read_bytes()
        attempt = InstallAttempt()
        self.assertTrue(attempt.cancel())
        with self.assertRaisesRegex(ValueError, "cancelada"):
            install.install(self.package, attempt=attempt)
        self.assertEqual(configuration.read_bytes(), before)
        self.assertEqual(list((install.root / "versiones").iterdir()), [])
        pending = InstallAttempt()
        unpack(self.package, self.destination, self.public, attempt=pending)
        pending.check(publishing=True)
        self.assertFalse(pending.cancel())

    def test_limite_de_espacio_antes_de_activar(self):
        from motor.release import check_capacity, CHUNK

        check_capacity(2048, 2048 + CHUNK)
        with self.assertRaisesRegex(ValueError, "Espacio insuficiente"):
            check_capacity(2048, 2048 + CHUNK - 1)
