import contextlib
import io
import tempfile
import unittest
from datetime import date
from pathlib import Path

from expediente import FIELDS, create_case, write_analysis
from motor.review import approve, current_approval
import estado_casos
import verificar_escritos


class DeliveryTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.path, self.review = create_case(self.root)
        self.folder = self.path.parent

    def problems(self):
        return "\n".join(verificar_escritos.check_descargo(self.path, delivery=True)[0])

    def test_valid_then_edited(self):
        self.assertFalse(self.problems())
        approve(self.path)
        self.assertTrue(current_approval(self.folder))
        self.path.with_suffix(".pdf").write_bytes(b"otra version")
        self.path.write_text(
            self.path.read_text(encoding="utf-8").replace("ZZ000ZZ", "ZZ000ZZ y XX123XX"), encoding="utf-8"
        )
        self.assertFalse(current_approval(self.folder))
        self.assertIn("otro valor de dominio", self.problems())
        self.assertIn("huella", self.problems())
        self.assertEqual(len(verificar_escritos.check_descargo(self.path)[1]), 2)
        with self.assertRaises(ValueError):
            approve(self.path)

    def test_identity_is_checked_in_the_header_and_not_exposed(self):
        write_analysis(self.folder, self.review, dict(FIELDS, dni="99999999"))
        self.assertIn("documento de identidad", self.problems())
        self.assertNotIn("99999999", self.problems())

    def test_evidence_and_findings(self):
        (self.folder / "aviso.txt").write_text("Otro", encoding="utf-8")
        self.review["observaciones"] = [
            dict(gravedad="critico", estado="pendiente", evidencia="página 1", consecuencia="Contradicción")
        ]
        self.review["pedidos"] = []
        write_analysis(self.folder, self.review)
        problems = self.problems()
        for expected in ("evidencia", "hallazgo", "pedido"):
            self.assertIn(expected, problems)

    def test_pending_only_blocks_delivery(self):
        self.path.write_text(
            self.path.read_text(encoding="utf-8").replace("Texto sintético.", "[COMPLETAR: dato].", 3),
            encoding="utf-8",
        )
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(verificar_escritos.main([str(self.path)]), 0)
            self.assertEqual(verificar_escritos.main(["--entrega", str(self.path)]), 1)
        self.assertEqual(output.getvalue().count("Campo pendiente"), 3)

    def test_deadlines_are_independent_and_errors_are_visible(self):
        def describe(**fields):
            write_analysis(self.folder, self.review, {**FIELDS, **fields})
            [case] = estado_casos.collect_cases(False, self.root / "juzgados")
            return estado_casos.describe(case, date(2026, 10, 10), lambda start, end: (end - start).days)[1]

        line = describe(
            fecha_notificacion="2026-10-02",
            vencimiento_descargo="2026-10-10",
            vencimiento_pago_voluntario="2026-10-09",
        )
        self.assertIn("VENCIDO", line)
        self.assertIn("HOY", line)
        line = describe(fecha_cupon="2026-12-01", vencimiento_descargo="2026-10-11", fecha_hecho="incorrecta")
        self.assertIn("SIN FECHA", line)
        self.assertIn("cupón impreso", line)
        self.assertIn("fecha inválida", line)
        self.assertIn("estado desconocido", describe(estado="mal-cargado"))
        self.assertIn("solo análisis", describe(alcance="analisis"))


class ConsoleTest(unittest.TestCase):
    def test_json_remains_plain_and_color_is_interactive(self):
        from motor.terminal import color_supported, label, SUCCESS
        import os

        self.assertFalse(color_supported(io.StringIO(), {"TERM": "xterm"}))
        self.assertEqual(label("listo", SUCCESS, False), "listo")
        self.assertIn("\033[", label("listo", SUCCESS, True))
        if hasattr(os, "openpty"):
            master, slave = os.openpty()
            self.addCleanup(os.close, master)
            with os.fdopen(slave, "w") as screen:
                self.assertTrue(color_supported(screen, {"TERM": "xterm"}))
                self.assertFalse(color_supported(screen, {"TERM": "xterm", "NO_COLOR": "1"}))
                self.assertFalse(color_supported(screen, {"TERM": "dumb"}))
