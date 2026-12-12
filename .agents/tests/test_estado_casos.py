"""Tests del listado de casos por vencimiento (datos de seguimiento al comienzo de analisis.md)."""
import contextlib
import io
import tempfile
import unittest
from datetime import date
from pathlib import Path

from soporte import load_script
from expediente import CASE, FIELDS

estado_casos = load_script(".agents/scripts/estado_casos.py", "estado_casos")
calcular_plazo = estado_casos.load_deadlines_module()

TODAY = date(2026, 10, 7)  # Miércoles.
HOLIDAY = date(2026, 10, 12)
FAKE_HOLIDAYS = {HOLIDAY: "feriado de prueba"}


def front_matter(**fields):
    lines = [f"{key}: {value}" for key, value in {"estado": "en-preparacion", **fields}.items()]
    return "---\n" + "\n".join(lines) + "\n---\n\n# Análisis\n"


class CasesTestBase(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.cases_directory = Path(directory.name)
        original = estado_casos.CASES_DIRECTORY
        estado_casos.CASES_DIRECTORY = self.cases_directory
        self.addCleanup(setattr, estado_casos, "CASES_DIRECTORY", original)
        non_working = calcular_plazo.NonWorkingDays(holiday_loader=lambda year: FAKE_HOLIDAYS)
        self.counter = estado_casos.make_business_day_counter(non_working)

    def add_case(self, relative, analysis=None):
        case_directory = self.cases_directory / relative
        case_directory.mkdir(parents=True)
        if analysis is not None:
            (case_directory / estado_casos.ANALYSIS_FILE_NAME).write_text(analysis, encoding="utf-8")


class ReadFrontMatterTest(unittest.TestCase):
    def read(self, content):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "analisis.md"
            path.write_text(content, encoding="utf-8")
            return estado_casos.read_front_matter(path)

    def test_values_comments_and_empty_fields(self):
        data = self.read("---\nestado: presentado   # comentario\nfecha_notificacion:\n---\n# Título\n")
        self.assertEqual(data, {"estado": "presentado", "fecha_notificacion": None})

    def test_without_block_or_unclosed_block_returns_nothing(self):
        self.assertEqual(self.read("# Análisis\nestado: presentado\n"), {})
        self.assertEqual(self.read("---\nestado: presentado\n# Análisis\n"), {})


class BusinessDayCounterTest(CasesTestBase):
    def test_weekends_and_holidays_are_skipped(self):
        self.assertEqual(self.counter(TODAY, date(2026, 10, 9)), 2)  # Jueves y viernes.
        self.assertEqual(self.counter(TODAY, date(2026, 10, 13)), 3)  # Salta el fin de semana y el feriado.
        self.assertEqual(self.counter(date(2026, 10, 9), TODAY), -2)


class DescribeCasesTest(CasesTestBase):
    def describe_only_case(self, analysis):
        self.add_case("faltas-1-x/perez-juan/1-1", analysis)
        [case] = estado_casos.collect_cases(include_all=False)
        return estado_casos.describe(case, TODAY, self.counter)

    def test_close_deadline_is_urgent(self):
        _, line, alert = self.describe_only_case(front_matter(vencimiento_descargo="2026-10-09"))
        self.assertTrue(alert)
        self.assertIn("URGENTE", line)
        self.assertIn("quedan 2 días hábiles", line)

    def test_distant_deadline_is_not_an_alert(self):
        _, line, alert = self.describe_only_case(front_matter(vencimiento_descargo="2026-11-30"))
        self.assertFalse(alert)
        self.assertIn("30/11/2026", line)

    def test_la_advertencia_del_otro_plazo_no_desaparece_al_registrar_un_vencimiento(self):
        note = "Falta confirmar el inicio del plazo del descargo"
        _, line, alert = self.describe_only_case(
            front_matter(fecha_notificacion="2026-10-01", vencimiento_pago_voluntario="2026-10-09", observaciones=note)
        )
        self.assertTrue(alert)
        self.assertIn("pago voluntario", line)
        self.assertEqual(line.count(note), 1)
        self.assertNotIn("descargo vence", line)

    def test_una_nota_de_seguimiento_no_modifica_el_umbral_ni_el_orden(self):
        note = "Documento contrastado con el aviso"
        order, line, alert = self.describe_only_case(
            front_matter(vencimiento_descargo="2026-11-30", observaciones=note)
        )
        self.assertEqual(order, date(2026, 11, 30))
        self.assertFalse(alert)
        self.assertEqual(line.count(note), 1)

    def test_nearest_future_deadline_is_shown(self):
        _, line, _ = self.describe_only_case(front_matter(vencimiento_pago_voluntario="2026-10-01", vencimiento_descargo="2026-11-30"))
        self.assertIn("descargo vence el 30/11/2026", line)

    def test_past_deadline_is_overdue(self):
        _, line, alert = self.describe_only_case(front_matter(vencimiento_descargo="2026-10-01"))
        self.assertTrue(alert)
        self.assertIn("VENCIDO", line)

    def test_missing_dates_explain_why(self):
        _, line, alert = self.describe_only_case(front_matter(observaciones="falta el acuse de recibo"))
        self.assertTrue(alert)
        self.assertIn("SIN FECHA", line)
        self.assertIn("falta la fecha de notificación (falta el acuse de recibo)", line)

    def test_analysis_without_front_matter_is_flagged(self):
        _, line, alert = self.describe_only_case("# Análisis sin datos\n")
        self.assertTrue(alert)
        self.assertIn("sin datos de seguimiento", line)


class CollectCasesTest(CasesTestBase):
    def test_recurso_solo_con_recepcion_de_la_resolucion(self):
        fields = dict(
            FIELDS,
            estado="en-recurso",
            fecha_notificacion="2026-10-01",
            vencimiento_descargo="2026-10-02",
            vencimiento_recurso="2026-10-09",
        )
        self.add_case(CASE, front_matter(**fields))
        pending, = estado_casos.collect_cases(False)
        self.assertEqual(pending["deadlines"], [])
        self.assertIn("vencimiento sin recepción acreditada", pending["issues"])
        analysis = self.cases_directory / CASE / "analisis.md"
        analysis.write_text(
            front_matter(**fields, fecha_notificacion_resolucion="2026-10-06"), encoding="utf-8"
        )
        confirmed, = estado_casos.collect_cases(False)
        self.assertEqual(confirmed["deadlines"], [(date(2026, 10, 9), "recurso")])
        _, notice, urgent = estado_casos.describe(confirmed, TODAY, self.counter)
        self.assertTrue(urgent)
        self.assertIn("recurso", notice)
        self.assertNotIn("VENCIDO", notice)

    def test_solo_analisis_sin_escrito_no_invalida_la_etapa(self):
        self.add_case(CASE, front_matter(**dict(FIELDS, alcance="analisis", etapa="listo")))
        case, = estado_casos.collect_cases(False)
        self.assertEqual(case["stage"], "listo")
        self.assertNotIn("repetir el control de entrega", case["issues"])
        self.assertIn("solo análisis", estado_casos.describe(case, TODAY, self.counter)[1])

    def test_closed_cases_and_cases_without_analysis_only_with_include_all(self):
        self.add_case("faltas-1-x/perez-juan/1-1", front_matter(estado="presentado"))
        self.add_case("faltas-1-x/perez-juan/2-2")
        self.assertEqual(estado_casos.collect_cases(include_all=False), [])
        states = {case["state"] for case in estado_casos.collect_cases(include_all=True)}
        self.assertEqual(states, {"presentado", "sin-seguimiento"})


class MainTest(CasesTestBase):
    def run_main(self, *arguments):
        original = estado_casos.load_business_day_counter
        estado_casos.load_business_day_counter = lambda: (self.counter, calcular_plazo.MissingHolidaysError)
        self.addCleanup(setattr, estado_casos, "load_business_day_counter", original)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            exit_code = estado_casos.main(["--hoy", TODAY.isoformat(), *arguments])
        return exit_code, output.getvalue()

    def test_alerts_exit_with_one_and_are_sorted_by_deadline(self):
        self.add_case("faltas-1-x/perez-juan/1-1", front_matter(vencimiento_descargo="2026-11-30"))
        self.add_case("faltas-1-x/perez-juan/2-2", front_matter(vencimiento_descargo="2026-10-09"))
        exit_code, output = self.run_main()
        self.assertEqual(exit_code, 0)
        self.assertLess(output.index("2-2"), output.index("1-1"))
        exit_code, output = self.run_main("--alertas")
        self.assertEqual(exit_code, 1)
        self.assertIn("2-2", output)
        self.assertNotIn("1-1", output)

    def test_no_alerts_exit_with_zero(self):
        self.add_case("faltas-1-x/perez-juan/1-1", front_matter(vencimiento_descargo="2026-11-30"))
        self.assertEqual(self.run_main("--alertas"), (0, ""))


if __name__ == "__main__":
    unittest.main()
