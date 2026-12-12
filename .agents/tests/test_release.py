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
from motor.locking import exclusive
from motor.release import (
    PLATFORM,
    RUNTIME_PATH,
    SIGNATURE,
    Installation,
    download,
    unpack,
    verify_bulletin,
    verify_installed,
)
from motor.storage import digest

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
