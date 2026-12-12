"""A5. Retención y recuperación bajo control del cliente, sin credenciales reales."""

import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from soporte import require_modules

require_modules("cryptography")
from motor.backups import restore
from motor.retention import close_day, retention
from motor.storage import Workspace, digest, read_json


class JornadaTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.space = Workspace(self.root / "datos")
        self.space.cases.mkdir(parents=True)
        self.document = self.space.cases / "acta.pdf"
        self.copies = self.root / "unidad"
        self.copies.mkdir()
        self.secret = "contraseña de ejercicio"
        self.day = date(2026, 10, 1)

    def test_politica_selecciona_siete_jornadas_y_cuatro_semanas(self):
        days = [self.day + timedelta(days=offset) for offset in range(60)]
        entries = [dict(fecha=day.isoformat(), archivo=str(index)) for index, day in enumerate(days)]
        daily, weekly = retention(entries)
        self.assertEqual([entry["archivo"] for entry in daily], list(map(str, range(59, 52, -1))))
        self.assertEqual(len(weekly), 4)
        sundays = [date.fromisoformat(entry["fecha"]) for entry in weekly]
        self.assertEqual([day.weekday() for day in sundays], [6] * 4)
        self.assertEqual((sundays[0] - sundays[-1]).days, 21)

    def test_cierre_sin_cambios_y_prueba_en_el_primer_cierre_de_cada_mes(self):
        self.assertFalse(close_day(self.space, self.copies, self.secret, self.day)["cambio"])
        self.document.write_bytes(b"documento de ejemplo")
        first = close_day(self.space, self.copies, self.secret, self.day)
        self.assertTrue(first["cambio"] and first["prueba"])
        second = close_day(self.space, self.copies, self.secret, self.day + timedelta(days=1))
        self.assertFalse(second["cambio"] or second["prueba"])
        next_month = close_day(self.space, self.copies, self.secret, date(2026, 11, 1))
        self.assertTrue(next_month["prueba"])
        self.assertEqual(first["archivo"], next_month["archivo"])
        self.assertEqual(len(list(self.copies.glob("*.copia"))), 1)
        status = read_json(self.space.private / "respaldos.json")
        self.assertIn("ultima_prueba", status)
        self.assertNotIn(self.secret, (self.space.private / "jornadas.json").read_text(encoding="utf-8"))

    def test_no_elimina_copias_manuales_y_conserva_la_anterior_ante_error(self):
        manual = self.copies / "archivo-personal.copia"
        manual.write_bytes(b"no pertenece al sistema")
        self.document.write_bytes(b"primera")
        first = close_day(self.space, self.copies, self.secret, self.day)
        original = self.copies / first["archivo"]
        checksum = digest(original)
        self.document.write_bytes(b"ultima")
        with self.assertRaises(ValueError):
            close_day(self.space, self.copies, "corta", self.day)
        self.assertEqual(digest(original), checksum)
        with self.assertRaisesRegex(ValueError, "contraseña incorrecta"):
            close_day(self.space, self.copies, "otra contraseña de ensayo", self.day)
        self.assertEqual(digest(original), checksum)
        latest = close_day(self.space, self.copies, self.secret, self.day)
        self.assertFalse(original.exists())
        self.assertEqual(manual.read_bytes(), b"no pertenece al sistema")
        restored = self.root / "restaurada"
        restore(self.copies / latest["archivo"], restored, self.secret)
        self.assertEqual((restored / "juzgados/acta.pdf").read_bytes(), b"ultima")
        self.copies.rename(self.root / "desconectada")
        with self.assertRaises(ValueError):
            close_day(self.space, self.copies, self.secret, self.day)
        self.assertFalse(self.copies.exists())
