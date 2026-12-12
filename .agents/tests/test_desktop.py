"""Ejercitar el asistente desde una versión instalada con datos y firmas descartables."""

import base64
import json
import os
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from soporte import load_script, require_modules

require_modules("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from motor.backups import backup
from motor.release import CONFIG, PLATFORM, RUNTIME_PATH, Installation, unpack
from motor.storage import Workspace, write_json

compiler = load_script(".agents/distribucion/compilar.py", "desktop_compiler")

# El proceso aislado importa exactamente los recursos instalados y sirve la interfaz sin abrir el navegador.
SERVER = """
import sys
sys.path.insert(0, '.agents/scripts')
from escritorio import Desktop, Installation, LocalServer, PROGRAM, DESCRIPTOR, read_json
install = Installation(PROGRAM.parent.parent, read_json(PROGRAM / DESCRIPTOR)['clave_publica'])
application = Desktop(install, None)
with LocalServer(application) as server:
    application.server = server
    print(server.entry, flush=True)
    server.serve_forever()
"""


class DesktopTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.key = Ed25519PrivateKey.generate()
        public = base64.b64encode(self.key.public_key().public_bytes_raw()).decode()
        self.install = Installation(self.root / "instalacion", public)
        self.original = Workspace(self.root / "unidad" / "archivo")
        self.original.cases.mkdir(parents=True)
        self.first = self.version("1.0.0")
        self.select(self.first)
        server = subprocess.Popen(
            [sys.executable, "-I", "-B", "-c", SERVER],
            cwd=self.first,
            stdout=subprocess.PIPE,
            text=True,
        )
        self.addCleanup(server.stdout.close)
        self.addCleanup(server.wait, timeout=10)
        self.addCleanup(server.terminate)
        self.origin, self.token = server.stdout.readline().strip().split("/#")

    def version(self, number):
        package = self.root / (number + ".margen")
        runtime = [(RUNTIME_PATH[PLATFORM], b"sin interprete ejecutable")]
        compiler.build(package, number, PLATFORM, self.key, runtime)
        program = self.install.root / "versiones" / number
        program.mkdir(parents=True)
        unpack(package, program, self.install.key)
        return program

    def select(self, program):
        write_json(self.install.root / CONFIG, {"activa": program.name, "datos": str(self.original.root)})

    def call(self, route, data=None, expected=200):
        payload = json.dumps(data).encode() if data is not None else None
        request = urllib.request.Request(
            self.origin + route,
            headers={"X-Sesion": self.token, "Content-Type": "application/json"},
            data=payload,
        )
        try:
            response = urllib.request.urlopen(request, timeout=10)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            result = json.load(response)
            self.assertEqual(response.status, expected, result)
            return result

    @unittest.skipUnless(os.name == "posix", "Permisos POSIX de una instalación anterior")
    def test_arranque_de_actualizacion_desde_el_asistente_anterior(self):
        second = self.version("1.1.0")
        data = self.install.root / "datos"
        (data / "juzgados").mkdir(parents=True)
        original = data / "juzgados/ejemplo.pdf"
        original.write_bytes(b"prueba")
        for folder in (second, data, self.original.root):
            folder.chmod(0o755)
        # La versión anterior extraía el programa con permisos heredados y
        # ejecutaba --comprobar desde el nuevo antes de cambiar la versión activa.
        for location in (self.original.root, data):
            config = {"activa": self.first.name, "datos": str(location), "clave_publica": self.install.key}
            write_json(self.install.root / CONFIG, config)
            result = subprocess.run(
                [sys.executable, "-I", "-B", ".agents/scripts/escritorio.py", "--comprobar"],
                cwd=second,
                capture_output=True,
                text=True,
                timeout=15,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("MARGEN_OK", result.stdout)
            self.assertEqual(second.stat().st_mode & 0o777, 0o700)
            self.assertEqual(self.original.root.stat().st_mode & 0o777, 0o755)
            self.assertEqual(data.stat().st_mode & 0o777, 0o700 if location == data else 0o755)
            self.assertEqual(original.read_bytes(), b"prueba")
            self.assertEqual(self.install.settings, config)

    def test_restore_and_switch_from_the_assistant_without_the_original_drive(self):
        document = self.original.cases / "ejemplo.txt"
        document.write_bytes(b"prueba local")
        password = "contraseña de pruebas sintéticas"
        archive = self.root / "ensayo.copia"
        backup(self.original, archive, password)
        self.original.root.parent.rename(self.root / "desconectada")
        state = self.call("/estado")
        self.assertEqual(state["datos"], str(self.original.root))
        self.assertFalse(state["datos_disponibles"])
        self.call("/ejemplo", {}, expected=409)
        destination = self.root / "recuperada"
        values = {"archivo": str(archive), "destino": str(destination), "clave": password}
        self.call("/restaurar", dict(values, clave="otra clave incorrecta"), expected=409)
        self.assertFalse(destination.exists())
        self.call("/restaurar", dict(values, destino=str(self.original.root)), expected=409)
        self.call("/restaurar", dict(values, destino=str(self.install.root / "datos")), expected=409)
        self.call("/restaurar", values)
        self.assertEqual(self.install.settings["datos"], str(self.original.root))
        self.call("/recuperar", {"datos": str(destination)})
        self.assertEqual((self.install.space.cases / document.name).read_bytes(), b"prueba local")
        state = self.call("/estado")
        self.assertTrue(state["datos_disponibles"])
        self.assertEqual(state["datos"], str(destination))
        self.assertFalse(self.original.root.parent.exists())

    def test_detectar_copia_anterior_sin_leer_documentos_ni_cambiar_su_configuracion(self):
        previous = self.root / "clon previo"
        (previous / ".git").mkdir(parents=True)
        (previous / ".agents/skills/analizar-acta").mkdir(parents=True)
        (previous / ".agents/skills/analizar-acta/SKILL.md").write_text("prueba", encoding="utf-8")
        case = previous / "juzgados/privado"
        case.mkdir(parents=True)
        (case / "nombre-reservado.pdf").write_bytes(b"contenido privado")
        config = (self.install.root / CONFIG).read_bytes()
        before = sorted(previous.rglob("*"))
        detected = self.call("/otra-copia", {"carpeta": str(previous)})
        self.assertEqual(detected["tipo"], "clon")
        self.assertNotIn("reservado", str(detected))
        self.assertIn("respaldo", detected["mensaje"])
        self.assertEqual(self.call("/otra-copia", {"carpeta": str(self.first)})["tipo"], "version")
        self.call("/otra-copia", {"carpeta": str(case)}, expected=409)
        self.assertEqual((self.install.root / CONFIG).read_bytes(), config)
        self.assertEqual(sorted(previous.rglob("*")), before)

    def test_instalador_no_sirve_expedientes_ni_admite_otros_origenes(self):
        for route in ("/casos", "/estadisticas", "/casos/id/archivo", "/panel.js"):
            self.call(route, expected=404)
        self.call("/panel", {}, expected=404)
        for headers in ({"Origin": "https://tercero.invalid", "X-Sesion": self.token}, {"Origin": self.origin}):
            request = urllib.request.Request(self.origin + "/estado", headers=headers)
            with self.assertRaises(urllib.error.HTTPError) as denied:
                urllib.request.urlopen(request, timeout=5)
            self.assertEqual(denied.exception.code, 403)
            denied.exception.close()

    def test_only_the_active_version_can_create_an_example(self):
        self.assertFalse(self.call("/estado")["requiere_reapertura"])
        second = self.version("2.0.0")
        self.select(second)
        state = self.call("/estado")
        self.assertTrue(state["requiere_reapertura"])
        self.assertEqual(state["version"], "2.0.0")
        self.assertEqual(state["candidata"], "1.0.0")
        self.assertIn("activa", self.call("/ejemplo", {}, expected=409)["error"])
        (second / ".agents/novedades.md").write_text("Novedades de prueba", encoding="utf-8")
        self.assertEqual(self.call("/estado")["novedades"], "Novedades de prueba")
        self.assertIn("cambios", self.call("/reabrir", {}, expected=409)["error"])
        self.select(self.first)
        self.assertFalse(self.call("/estado")["requiere_reapertura"])
