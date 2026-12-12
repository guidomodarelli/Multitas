"""Verificar con Git real qué archivos de una sesión entran al versionado del clon."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from soporte import PROJECT_ROOT


@unittest.skipUnless(shutil.which("git"), "El producto distribuido funciona sin Git.")
class VersioningTest(unittest.TestCase):
    def test_generated_files_stay_local_originals_remain_trackable(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            shutil.copyfile(PROJECT_ROOT / ".gitignore", root / ".gitignore")
            case = "juzgados/jait-demo/ejemplo-ana/00-000-00000001-0/"
            ignored = ["entrada/acta.pdf", ".privado/tienda/ensayo.clave", ".privado/lotes/prueba.json"]
            ignored += [case + name for name in ("control.json", "presentacion.zip", "presentacion-2.zip")]
            ignored += [
                case + stem + suffix + "." + extension
                for stem in ("descargo", "analisis", "borrador")
                for suffix in ("", "-2", "-10")
                for extension in ("pdf", "docx")
            ]
            originals = [
                case + name
                for name in (
                    "analisis.md",
                    "descargo.md",
                    "acta.pdf",
                    "prueba.jpg",
                    "escrito-original.docx",
                    "descargo-anterior.pdf",
                    "pruebas.zip",
                )
            ]
            result = subprocess.run(
                ["git", "check-ignore", "--no-index", "--stdin"],
                cwd=root,
                input="\n".join(ignored + originals) + "\n",
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(set(result.stdout.splitlines()), set(ignored))
