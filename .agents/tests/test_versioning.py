"""Verificar con Git real qué archivos de una sesión entran al versionado del clon."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from soporte import PROJECT_ROOT, load_script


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


class AuthorizedOriginTest(unittest.TestCase):
    """El versionado publica solo en el repositorio `Multitas`."""

    @classmethod
    def setUpClass(cls):
        cls.versioning = load_script(".agents/scripts/versionar_cambios.py", "versionar_cambios")

    def test_accepts_the_repository_over_ssh_and_https(self):
        for url in (
            "git@github.com:guidomodarelli/Multitas.git",
            "ssh://git@github.com/guidomodarelli/Multitas.git",
            "https://github.com/guidomodarelli/Multitas",
        ):
            with self.subTest(url=url):
                self.assertTrue(self.versioning.is_authorized_origin([url]))

    def test_rejects_previous_name_foreign_or_multiple_origins(self):
        for urls in (
            ["https://github.com/guidomodarelli/Redaccion-de-actas.git"],
            ["git@github.com:otra-cuenta/Multitas.git"],
            ["git@github.com:guidomodarelli/Multitas.git", "https://github.com/guidomodarelli/Multitas"],
            [],
        ):
            with self.subTest(urls=urls):
                self.assertFalse(self.versioning.is_authorized_origin(urls))
