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
            ignored = ["entrada/acta.pdf", ".privado/configuracion.json", ".privado/lotes/prueba.json"]
            ignored.append("entrada/Acta de infracción.pdf")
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
                    "Acta de infracción.pdf",
                    "prueba.jpg",
                    "escrito-original.docx",
                    "descargo-anterior.pdf",
                    "pruebas.zip",
                )
            ]
            # El modo texto de Windows agrega CR a los nombres delimitados por LF.
            # Git acepta rutas literales sin comillas al separar por NUL en ambos sentidos.
            result = subprocess.run(
                ["git", "check-ignore", "--no-index", "--stdin", "-z"],
                cwd=root,
                input=("\0".join(ignored + originals) + "\0").encode("utf-8"),
                capture_output=True,
                check=True,
            )
            paths = result.stdout.decode("utf-8").removesuffix("\0").split("\0")
            self.assertCountEqual(paths, ignored)
