"""Instalación privada sin Git, con el mismo recorrido desde ambas entradas de skills."""

import sys
import tempfile
import unittest
from pathlib import Path

from soporte import load_script, require_modules

require_modules("pymupdf", "lxml", "docx", "cryptography", "markdown")

from motor.storage import write_json
from recorrido import exercise_chat_commands

compiler = load_script(".agents/distribucion/compilar.py", "compilador_flujo")


class IntegratedFlow(unittest.TestCase):
    def test_private_installation_without_development_tools(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            program = root / "versiones/1.6.1"
            data = root / "datos"
            (data / "juzgados").mkdir(parents=True)
            for name, content in compiler.approved_files():
                path = program / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content)
            write_json(program / "instalacion.json", {"version": "1.6.1"})
            write_json(root / "configuracion.json", {"datos": str(data)})
            result = exercise_chat_commands(program, Path(sys.executable), data)
            self.assertTrue(all(result.values()))
            self.assertFalse((program / "juzgados").exists())
            self.assertFalse((program / ".git").exists())
