"""Recorrido desde el cotejo de fuentes hasta una resolución parcial."""

import tempfile
import unittest
from pathlib import Path

from expediente import CASE, SOURCE, create_case, write_analysis
from motor.events import add_event, history, revision
from motor.storage import Workspace, read_front_matter
from verificar_escritos import check_descargo


class DecisionsTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.space = Workspace(Path(directory.name).resolve())
        self.path, self.review = create_case(self.space.root)
        self.folder = self.path.parent

    def test_same_statute_other_passage_wrong_version_and_discarded_argument(self):
        self.review["fuentes"][0].update(
            url=SOURCE.replace("28.", "29."),
            version_hecho="previa",
            cita="Referencia de prueba",
            texto="No admite el planteo.",
        )
        self.review["defensas"][0]["decision"] = "descartar"
        write_analysis(self.folder, self.review)
        issues = "\n".join(check_descargo(self.path, delivery=True)[0])
        for key in ("pasajes", "temporal", "cita literal", "descartada", "otro artículo"):
            self.assertIn(key, issues)

    def test_concurrent_edits_archive_and_partial_resolution(self):
        submitted = self.folder / "presentado.txt"
        submitted.write_bytes(self.path.read_bytes())
        stale = revision(self.folder)
        entry = dict(tipo="presentacion", medio="mesa", fecha="2026-10-05", presentado=submitted.name)
        saved = add_event(self.space, CASE, entry, stale)
        self.assertEqual(saved["estado_cargo"], "informado")
        with self.assertRaisesRegex(ValueError, "cambió"):
            add_event(self.space, CASE, entry, stale)
        add_event(self.space, CASE, entry, revision(self.folder))
        self.assertEqual(len(history(self.folder)), 1)
        self.path.write_text("Edición posterior", encoding="utf-8")
        (self.folder / "fallo.txt").write_text("Resultado de prueba", encoding="utf-8")
        result = dict(
            tipo="resolucion",
            fecha="2026-10-09",
            autoridad="Juzgado Demo",
            documento="fallo.txt",
            resultado="parcial",
            accion="obtener constancia",
            dispositivo="parcial",
            planteos=[
                dict(id="prueba", pagina=1, resultado="acogido", pasaje="primer punto"),
                dict(id="segundo", pagina=2, resultado="omitido", pasaje="sin tratamiento"),
            ],
        )
        with self.assertRaisesRegex(ValueError, "recepción"):
            add_event(self.space, CASE, dict(result, vencimiento="2026-10-20"), revision(self.folder))
        add_event(self.space, CASE, result, revision(self.folder))
        events = history(self.folder)
        self.assertEqual(saved["presentado_sha256"], events[0]["presentado_sha256"])
        self.assertEqual(events[1]["planteos"][1]["resultado"], "omitido")
        self.assertIsNone(read_front_matter(self.folder / "analisis.md")["vencimiento_recurso"])
