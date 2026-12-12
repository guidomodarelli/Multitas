"""A5. Retención y recuperación bajo control del cliente, sin credenciales reales."""

import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from soporte import PROJECT_ROOT, require_modules

require_modules("cryptography")
from motor.backups import backup, inventory, migrate, restore, revert
from motor.retention import close_day, retention
from motor.storage import Workspace, digest, read_json, workspace, write_json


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

    @unittest.skipUnless(os.name == "posix", "La limitación de escritura de esta prueba es POSIX")
    def test_interrumpir_escritura_con_limite_real_preserva_respaldo_anterior(self):
        self.document.write_bytes(b"original")
        preserved = self.copies / "primera.copia"
        backup(self.space, preserved, self.secret)
        expected = digest(preserved)
        self.document.write_bytes(os.urandom(8192))
        incomplete = self.copies / "interrumpida.copia"
        script = """
from pathlib import Path
import errno
import resource
import sys
from motor.backups import backup
from motor.storage import Workspace
resource.setrlimit(resource.RLIMIT_FSIZE, (1024, 1024))
try:
    backup(Workspace(Path(sys.argv[1])), Path(sys.argv[2]), 'contraseña de ejercicio')
except OSError as error:
    if error.errno != errno.EFBIG:
        raise
else:
    raise AssertionError('La escritura debió superar el límite real del proceso de ensayo.')
"""
        subprocess.run(
            [sys.executable, "-B", "-c", script, str(self.space.root), str(incomplete)],
            cwd=PROJECT_ROOT / ".agents/scripts",
            check=True,
            timeout=15,
        )
        self.assertFalse(incomplete.exists())
        self.assertEqual(digest(preserved), expected)
        self.assertEqual(list(self.copies.iterdir()), [preserved])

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

    def test_migrar_y_revertir_conservan_la_rotacion_y_la_prueba_del_mes(self):
        program = self.space.root
        destination = self.root / "traslado"
        manual = self.copies / "migracion.copia"
        # Cuatro domingos anteriores y los seis días previos al 1 de octubre.
        for offset in (32, 25, 18, 11, *range(6, 0, -1)):
            day = self.day - timedelta(days=offset)
            self.document.write_bytes(day.isoformat().encode())
            close_day(self.space, self.copies, self.secret, day)
        retained = set(self.copies.iterdir())
        self.document.write_bytes(b"primera")
        first = close_day(self.space, self.copies, self.secret, self.day)
        previous = self.copies / first["archivo"]
        last_drill = read_json(self.space.private / "respaldos.json")["ultima_prueba"]
        records = inventory(self.space)
        self.assertEqual(migrate(program, destination, manual, self.secret), len(records))
        checksum = digest(manual)
        current = workspace(program)
        self.assertEqual(inventory(current), records)
        same = close_day(current, self.copies, self.secret, self.day)
        self.assertFalse(same["cambio"] or same["prueba"])
        self.assertEqual(same["archivo"], first["archivo"])
        self.assertEqual((same["diarias"], same["semanales"]), (7, 4))
        self.assertEqual(read_json(current.private / "respaldos.json")["ultima_prueba"], last_drill)

        # Rotar dos veces el mismo día deja nuevamente los documentos iniciales.
        document = current.cases / self.document.name
        for content in (b"segunda", b"primera"):
            document.write_bytes(content)
            latest = close_day(current, self.copies, self.secret, self.day)
            self.assertTrue(latest["cambio"])
            self.assertFalse(latest["prueba"])
        self.assertFalse(previous.exists())
        next_month = date(2026, 11, 1)
        self.assertTrue(close_day(current, self.copies, self.secret, next_month)["prueba"])
        next_drill = read_json(current.private / "respaldos.json")["ultima_prueba"]
        revert(program)
        self.assertEqual(workspace(program), self.space)
        again = close_day(self.space, self.copies, self.secret, next_month)
        self.assertFalse(again["cambio"] or again["prueba"])
        self.assertEqual(again["archivo"], latest["archivo"])
        self.assertEqual(read_json(self.space.private / "respaldos.json")["ultima_prueba"], next_drill)
        self.assertEqual(digest(manual), checksum)
        self.assertEqual((again["diarias"], again["semanales"]), (7, 4))
        self.assertEqual(set(self.copies.iterdir()), retained | {manual, self.copies / latest["archivo"]})

        # El respaldo portátil no debe vincular otro equipo con la unidad original.
        restored = Workspace(self.root / "recuperada")
        restore(manual, restored.root, self.secret)
        self.assertEqual(inventory(restored), records)
        self.assertFalse((restored.private / "jornadas.json").exists())
        self.assertNotIn("ultima_prueba", read_json(restored.private / "respaldos.json"))

    def test_reanudar_y_revertir_respetan_un_registro_ajeno(self):
        program = self.space.root
        self.document.write_bytes(b"primera")
        close_day(self.space, self.copies, self.secret, self.day)
        destination = Workspace(self.root / "traslado")
        manual = self.copies / "migracion.copia"
        backup(self.space, manual, self.secret)
        write_json(
            self.space.private / "migracion.json", {"destino": str(destination.root), "respaldo": str(manual)}
        )
        other = {"destino": str(self.root / "otra unidad"), "copias": []}
        journal = destination.private / "jornadas.json"
        write_json(journal, other)
        with self.assertRaisesRegex(ValueError, "otros cambios"):
            migrate(program, destination.root, manual, self.secret)
        self.assertEqual(read_json(journal), other)
        self.assertEqual(workspace(program), self.space)
        journal.unlink()
        migrate(program, destination.root, manual, self.secret)
        original = self.space.private / "jornadas.json"
        write_json(original, other)
        with self.assertRaisesRegex(ValueError, "otros cambios"):
            revert(program)
        self.assertEqual(read_json(original), other)
        self.assertEqual(workspace(program), destination)
