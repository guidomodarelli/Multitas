import os
import tempfile
import unittest
from pathlib import Path

from soporte import require_modules

require_modules("lxml", "pymupdf", "markdown", "docx", "cryptography")
from zipfile import ZipFile

import pymupdf
from docx import Document
from expediente import create_case, write_analysis
from lxml import html
from motor.backups import backup, inventory, migrate, restore, revert
from motor.exports import bundle, export, pdf_engine, validate
from motor.storage import Workspace, digest, workspace


class WorkspaceTest(unittest.TestCase):
    def test_ruta_equivalente_admite_consulta_migracion_y_reversion(self):
        from estado_casos import collect_cases
        from motor.storage import configuration

        alias = self.program / "juzgados" / ".."
        expected = inventory(self.space)
        [case] = collect_cases(True, alias / "juzgados")
        self.assertEqual(case["relative"], self.folder.relative_to(self.space.cases).as_posix())
        self.assertEqual(inventory(workspace(alias)), expected)
        migrate(alias, self.destination, self.backup, self.password)
        self.assertEqual(inventory(workspace(alias)), expected)
        revert(alias)
        self.assertFalse(configuration(self.program).exists())
        self.assertEqual(inventory(workspace(alias)), expected)

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.program = self.root / "clon"
        self.path, self.review = create_case(self.program)
        self.folder = self.path.parent
        self.space = Workspace(self.program)
        self.destination = self.root / "ubicación con acento"
        self.backup = self.root / "ensayo.copia"
        self.password = "contraseña de pruebas sintéticas"

    @unittest.skipUnless(os.name == "posix", "Modos de directorio POSIX")
    def test_migrar_y_restaurar_a_raices_privadas_sin_restringir_el_directorio_padre(self):
        shared = self.root / "compartido"
        shared.mkdir()
        shared.chmod(0o755)
        previous = os.umask(0o022)
        self.addCleanup(os.umask, previous)
        migrated, recovered = shared / "migrado", shared / "restaurado"
        migrate(self.program, migrated, self.backup, self.password)
        restore(self.backup, recovered, self.password)
        for folder in (migrated, recovered):
            with self.subTest(operacion=folder.name):
                self.assertEqual(folder.stat().st_mode & 0o777, 0o700)
                self.assertEqual(inventory(Workspace(folder)), inventory(self.space))
        self.assertEqual(shared.stat().st_mode & 0o777, 0o755)

    def test_encrypted_backup_corruption_and_separate_restore(self):
        self.space.inbox.mkdir()
        (self.space.inbox / "pendiente.pdf").write_bytes(b"preservar entrada")
        backup(self.space, self.backup, self.password)
        self.assertNotIn(b"pendiente.pdf", self.backup.read_bytes())
        corrupted = self.root / "alterado"
        corrupted.write_bytes(self.backup.read_bytes()[:-1] + bytes([self.backup.read_bytes()[-1] ^ 1]))
        with self.assertRaisesRegex(ValueError, "alterado"):
            restore(corrupted, self.destination, self.password)
        self.assertFalse(self.destination.exists())
        restore(self.backup, self.destination, self.password)
        self.assertEqual(inventory(Workspace(self.destination)), inventory(self.space))
        with self.assertRaisesRegex(ValueError, "nueva"):
            restore(self.backup, self.destination, self.password)

    def test_migration_and_rollback_preserve_both_copies(self):
        before = inventory(self.space)
        migrate(self.program, self.destination, self.backup, self.password)
        self.assertEqual(workspace(self.program).root, self.destination)
        self.assertEqual(inventory(workspace(self.program)), before)
        revert(self.program)
        self.assertEqual(workspace(self.program).root, self.program)
        self.assertEqual(inventory(Workspace(self.destination)), before)
        self.assertEqual(inventory(self.space), before)

    def test_new_work_blocks_rollback_and_unsafe_destination(self):
        with self.assertRaises(ValueError):
            migrate(self.program, self.program / "privado", self.backup, self.password)
        migrate(self.program, self.destination, self.backup, self.password)
        (self.destination / "juzgados" / "nuevo.pdf").write_bytes(b"nuevo")
        with self.assertRaisesRegex(ValueError, "posteriores"):
            revert(self.program)
        self.assertEqual(workspace(self.program).root, self.destination)

    def test_docx_pdf_and_preserved_manual_edits(self):
        for extension in ("docx", "pdf"):
            first = export(self.folder, extension)
            self.assertEqual(first["enlaces"], 1)
            self.assertEqual(first, export(self.folder, extension))
            target = self.folder / first["archivo"]
            target.write_bytes(b"edicion manual")
            self.assertNotEqual(first, export(self.folder, extension))
            self.assertEqual(target.read_bytes(), b"edicion manual")
        self.path.write_text(self.path.read_text(encoding="utf-8") + "\n[COMPLETAR]", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "borrador"):
            export(self.folder, "pdf")
        result = export(self.folder, "pdf", allow_draft=True)
        self.assertEqual(result["archivo"], "borrador.pdf")
        with pymupdf.open(self.folder / result["archivo"]) as document:
            self.assertIn("BORRADOR", document[0].get_text())

    def test_nested_lists_keep_order_markers_and_continuation_paragraphs(self):
        markdown = """- **Documentación** inicial
    1. Acta [sellada](https://example.org/prueba) original
        - Copia simple
    2. Aviso postal
- Descargo

## Notas

1. Informe

    - Anexo

    Observación adicional

2. Cierre"""
        (self.folder / "analisis.md").write_text(markdown, encoding="utf-8")
        expected = [
            "• Documentación inicial",
            "1. Acta sellada original",
            "• Copia simple",
            "2. Aviso postal",
            "• Descargo",
            "Notas",
            "1. Informe",
            "• Anexo",
            "Observación adicional",
            "2. Cierre",
        ]
        for extension in ("pdf", "docx"):
            with self.subTest(extension=extension):
                result = export(self.folder, extension, source="analisis.md")
                self.assertEqual(result["enlaces"], 1)
                target = self.folder / result["archivo"]
                if extension == "pdf":
                    with pymupdf.open(target) as document:
                        lines = [line for page in document for line in page.get_text().splitlines()]
                    self.assertEqual([" ".join(line.split()).replace("○", "•") for line in lines], expected)
                else:
                    paragraphs = Document(target).paragraphs
                    self.assertEqual([paragraph.text for paragraph in paragraphs], expected)
                    indents = [paragraph.paragraph_format.left_indent for paragraph in paragraphs]
                    self.assertLess(indents[0], indents[1])
                    self.assertLess(indents[1], indents[2])
                    self.assertEqual(indents[1], indents[3])
                    self.assertEqual(indents[6], indents[8])

    def test_nested_lists_reject_missing_or_reordered_text(self):
        markdown = "- **Acta** original\n    - Anexo\n    - Copia\n- Cierre"
        expected = html.fragment_fromstring(pdf_engine().render_html(markdown), create_parent="main")
        for changed in (
            markdown.replace("**Acta** original", "Otro documento"),
            markdown.replace("    - Anexo\n", ""),
            markdown.replace("Anexo\n    - Copia", "Copia\n    - Anexo"),
            markdown.replace("**Acta** original", "**Acta** sin original"),
        ):
            (self.folder / "analisis.md").write_text(changed, encoding="utf-8")
            for extension in ("pdf", "docx"):
                with self.subTest(extension=extension, changed=changed):
                    result = export(self.folder, extension, source="analisis.md")
                    with self.assertRaisesRegex(ValueError, "Falta texto o cambió su orden"):
                        validate(self.folder / result["archivo"], expected)

    def test_zip_matches_preview_and_excludes_other_evidence(self):
        attachments = ["foto.jpg", "acta.pdf"]
        for name in [*attachments, "compartido.pdf"]:
            item = self.folder / name
            item.write_bytes(name.encode())
            self.review["documentos"][name] = digest(item)
        self.review["adjuntos_individuales"] = attachments
        write_analysis(self.folder, self.review)
        name = export(self.folder, "pdf")["archivo"]
        preview = bundle(self.folder, name, attachments)
        for forbidden in ["analisis.md", "compartido.pdf", "../otro.pdf"]:
            with self.assertRaises(ValueError):
                bundle(self.folder, name, [forbidden], preview=False)
        with ZipFile(self.folder / bundle(self.folder, name, attachments, preview=False)) as archive:
            self.assertEqual(archive.namelist(), preview)
            self.assertEqual(preview, [name, *attachments])
