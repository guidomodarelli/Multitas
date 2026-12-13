"""Instalación privada sin Git, con el mismo recorrido desde ambas entradas de skills."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from soporte import PROJECT_ROOT, load_script, require_modules

require_modules("pymupdf", "lxml", "docx", "cryptography", "markdown")

from acta_sintetica import generate_fixture
from expediente import CASE, create_case
from motor.constants import PRIVATE
from motor.storage import read_json, write_json
from recorrido import exercise_chat_commands

project = load_script(".agents/distribucion/proyecto.py", "proyecto_flujo")


class IntegratedFlow(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name).resolve()
        # Copia con los mismos recursos que el ZIP y datos privados fuera del programa.
        self.program = root / "Multitas"
        self.data = root / "datos"
        (self.data / "juzgados").mkdir(parents=True)
        for name, content in project.resources(PROJECT_ROOT):
            path = self.program / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        write_json(self.program / PRIVATE / "configuracion.json", {"datos": str(self.data)})
        self.interpreter = Path(sys.executable)
        if self.interpreter.parent.name == "runtime" and any(self.interpreter.parent.glob("python*._pth")):
            # La distribución embebida de Windows importa desde rutas relativas al intérprete.
            shutil.copytree(self.interpreter.parent, self.program / "runtime")
            self.interpreter = self.program / "runtime" / self.interpreter.name

    def test_private_installation_without_development_tools(self):
        result = exercise_chat_commands(self.program, self.interpreter, self.data)
        self.assertTrue(all(result.values()))
        self.assertFalse((self.program / "juzgados").exists())
        self.assertFalse((self.program / ".git").exists())

    def test_la_terminal_solo_informa_totales_aunque_las_hojas_legibles_discrepen(self):
        inbox = self.data / "entrada"
        inbox.mkdir()
        generate_fixture(inbox / "aviso con dos autoridades.pdf", conflict=True)
        for _ in range(2):
            result = subprocess.run(
                [self.interpreter, "-B", ".agents/scripts/asistente.py", "lote", "ejercicio", "--sin-ocr"],
                cwd=self.program,
                capture_output=True,
                text=True,
                timeout=30,
                check=True,
            )
            self.assertEqual(
                json.loads(result.stdout),
                dict(archivos=1, actas=1, duplicados=0, errores=0, paginas_pendientes=0, actas_con_consultas=1),
            )
        report = read_json(self.data / ".privado/lotes/ejercicio.json")
        self.assertEqual(report["grupos"]["00-000-00000001-0"]["conflictos"], ["juzgado"])
        self.assertFalse(list((self.data / "juzgados").iterdir()))

    def test_gestion_desde_el_agente_rechaza_versiones_obsoletas(self):
        def request(*args, expected=0):
            result = subprocess.run(
                [self.interpreter, "-B", "-X", "utf8", ".agents/scripts/asistente.py", *args],
                cwd=self.program, capture_output=True, encoding="utf-8", timeout=30,
            )
            self.assertEqual(result.returncode, expected, result.stderr)
            return result.stderr if expected else json.loads(result.stdout)

        path, _ = create_case(self.data)
        generate_fixture(path.parent / "acta.pdf")
        rows = request("casos", "--persona", "ana", "--juzgado", "demo", "--alertas")
        self.assertEqual(rows["total"], 1)
        self.assertEqual(rows["casos"][0]["caso"], CASE)
        self.assertEqual(request("estadisticas", "--cargo", "otra")["total"], 1)
        self.assertEqual(request("casos", "--cargo", "velocidad")["total"], 0)
        self.assertIn("fechas", request("casos", "--desde", "2026-02-30", expected=1))
        view = request("detalle", CASE)
        self.assertFalse(view["aprobado"])
        self.assertIn("acta.pdf", view["archivos"])
        path.write_text("Edición posterior", encoding="utf-8")
        failure = request("exportar", CASE, "pdf", "--version", view["version"], expected=1)
        self.assertIn("cambió", failure)
        self.assertFalse(path.with_suffix(".pdf").exists())
        request("panel", expected=2)
        self.data.rename(self.data.with_name("desconectado"))
        self.assertIn("inaccesibles", request("casos", expected=1))
