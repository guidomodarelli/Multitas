"""Instalación privada sin Git, con el mismo recorrido desde ambas entradas de skills."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from soporte import load_script, require_modules

require_modules("pymupdf", "lxml", "docx", "cryptography", "markdown")

from acta_sintetica import generate_fixture
from motor.storage import read_json, write_json
from recorrido import exercise_chat_commands

compiler = load_script(".agents/distribucion/compilar.py", "compilador_flujo")


class IntegratedFlow(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name).resolve()
        self.program = root / "versiones/1.6.1"
        self.data = root / "datos"
        (self.data / "juzgados").mkdir(parents=True)
        for name, content in compiler.approved_files():
            path = self.program / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        write_json(self.program / "instalacion.json", {"version": "1.6.1"})
        write_json(root / "configuracion.json", {"datos": str(self.data)})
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
