import tempfile
import unittest
from pathlib import Path

from soporte import require_modules

require_modules("lxml", "pymupdf", "markdown", "docx", "cryptography")
from zipfile import ZipFile

from expediente import create_case, write_analysis
from motor.backups import backup, inventory, migrate, restore, revert
from motor.exports import export, bundle
from motor.storage import Workspace, digest, workspace


class WorkspaceTest(unittest.TestCase):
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
        import pymupdf

        with pymupdf.open(self.folder / result["archivo"]) as document:
            self.assertIn("BORRADOR", document[0].get_text())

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
