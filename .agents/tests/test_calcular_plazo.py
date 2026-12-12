"""Tests del cálculo de plazos y de la actualización de feriados (skill calcular-plazos)."""
import json
import tempfile
import unittest
import urllib.error
from datetime import date
from pathlib import Path

from soporte import load_script

calcular_plazo = load_script(".agents/skills/calcular-plazos/scripts/calcular_plazo.py", "calcular_plazo")

# Feriados 2026 que intervienen en los casos de prueba (tomados del JSON oficial).
HOLIDAYS_2026 = {
    date(2026, 8, 17): "Paso a la Inmortalidad del Gral. José de San Martín",
    date(2026, 10, 12): "Día de la Raza",
}


def official_item(day, kind, name):
    return {"item": {"name": name, "additionalProperty": {"name": "tipo", "value": kind}, "startDate": day}}


OFFICIAL_SAMPLE = {
    "mainEntity": {
        "itemListElement": [
            official_item("2026-01-01", "inamovible", "Año Nuevo"),
            official_item("2026-03-20", "no_laborable", "Ramadán (c)"),
            official_item("2026-03-23", "turistico", "Día no laborable con fines turísticos"),
            official_item("2026-06-15", "trasladable", "Güemes (17/6)"),
            official_item("2026-11-10", "especial", 'Papa (<a href="/x">feriado en Córdoba y Ciudad Autónoma de Buenos Aires</a>)'),
            official_item("2026-11-11", "especial", 'Papa (<a href="/x">feriado en Provincia de Buenos Aires</a>)'),
            official_item("2027-01-01", "inamovible", "Año nuevo"),
        ]
    }
}


class ComputeDeadlineTest(unittest.TestCase):
    def setUp(self):
        self.non_working = calcular_plazo.NonWorkingDays(holiday_loader=lambda year: HOLIDAYS_2026)

    def test_business_days_skip_weekends_and_holidays(self):
        deadline, skipped, moved = calcular_plazo.compute_deadline(date(2026, 8, 7), 30, "habiles", self.non_working)
        self.assertEqual(deadline, date(2026, 9, 21))
        self.assertEqual([day for day, _ in skipped], [date(2026, 8, 17)])
        self.assertFalse(moved)

    def test_chained_term_starts_after_first_deadline(self):
        deadline, skipped, _ = calcular_plazo.compute_deadline(date(2026, 9, 21), 15, "habiles", self.non_working)
        self.assertEqual(deadline, date(2026, 10, 13))
        self.assertEqual([day for day, _ in skipped], [date(2026, 10, 12)])

    def test_calendar_days_ending_on_sunday_move_to_next_business_day(self):
        deadline, _, moved = calcular_plazo.compute_deadline(date(2026, 8, 7), 30, "corridos", self.non_working)
        self.assertEqual(deadline, date(2026, 9, 7))
        self.assertTrue(moved)

    def test_manual_exclusions_are_skipped(self):
        non_working = calcular_plazo.NonWorkingDays([date(2026, 9, 1)], holiday_loader=lambda year: HOLIDAYS_2026)
        deadline, skipped, _ = calcular_plazo.compute_deadline(date(2026, 8, 31), 1, "habiles", non_working)
        self.assertEqual(deadline, date(2026, 9, 2))
        self.assertEqual(skipped[0][0], date(2026, 9, 1))

    def test_zero_days_is_rejected(self):
        with self.assertRaises(ValueError):
            calcular_plazo.compute_deadline(date(2026, 8, 7), 0, "habiles", self.non_working)

    def test_cambio_de_anio_respeta_calendario_y_asueto_solo_en_ese_expediente(self):
        holiday = date(2027, 1, 1)
        calendars = {2026: {}, 2027: {holiday: "Feriado sintético"}}
        regular = calcular_plazo.NonWorkingDays(holiday_loader=calendars.__getitem__)
        local = calcular_plazo.NonWorkingDays([date(2027, 1, 4)], holiday_loader=calendars.__getitem__)
        start = date(2026, 12, 30)
        for calendar, last_day in ((regular, 4), (local, 5), (regular, 4)):
            deadline, omitted, moved = calcular_plazo.compute_deadline(start, 2, "habiles", calendar)
            self.assertEqual(deadline, date(2027, 1, last_day))
            self.assertEqual([day for day, _ in omitted], [holiday] + ([date(2027, 1, 4)] if last_day == 5 else []))
            self.assertFalse(moved)

    def test_sin_calendario_del_anio_siguiente_no_proyecta_el_anterior(self):
        def calendar(year):
            if year == 2026:
                return HOLIDAYS_2026
            raise calcular_plazo.MissingHolidaysError("Año de prueba sin calendario")

        days = calcular_plazo.NonWorkingDays(holiday_loader=calendar)
        for kind in ("habiles", "corridos"):
            with self.subTest(tipo=kind), self.assertRaises(calcular_plazo.MissingHolidaysError):
                calcular_plazo.compute_deadline(date(2026, 12, 30), 2, kind, days)


class OfficialHolidaysTest(unittest.TestCase):
    def test_conversion_classifies_by_type_and_province(self):
        converted = calcular_plazo.convert_official_holidays(OFFICIAL_SAMPLE, 2026, date(2026, 10, 7))
        non_working = {entry["fecha"] for entry in converted["inhabiles"]}
        self.assertEqual(non_working, {"2026-01-01", "2026-03-23", "2026-06-15", "2026-11-11"})
        self.assertEqual([entry["fecha"] for entry in converted["no_laborables_optativos"]], ["2026-03-20"])
        self.assertEqual([entry["fecha"] for entry in converted["especiales_otras_jurisdicciones"]], ["2026-11-10"])
        special = next(entry for entry in converted["inhabiles"] if entry["fecha"] == "2026-11-11")
        self.assertNotIn("<a", special["motivo"])

    def test_missing_year_is_downloaded_and_saved(self):
        with tempfile.TemporaryDirectory() as directory:
            holidays = calcular_plazo.load_holidays(2026, Path(directory), today=date(2026, 10, 7), download=lambda year: OFFICIAL_SAMPLE)
            self.assertIn(date(2026, 11, 11), holidays)
            saved = json.loads((Path(directory) / "feriados-2026.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["consultado"], "2026-10-07")

    def test_unpublished_year_without_cache_refuses_to_compute(self):
        def not_published(year):
            raise urllib.error.URLError("HTTP Error 404: Not Found")

        with tempfile.TemporaryDirectory() as directory, self.assertRaises(calcular_plazo.MissingHolidaysError):
            calcular_plazo.load_holidays(2027, Path(directory), today=date(2026, 10, 7), download=not_published)

    def test_failed_refresh_uses_cache_with_warning(self):
        def offline(year):
            raise urllib.error.URLError("sin conexión")

        with tempfile.TemporaryDirectory() as directory:
            stale = calcular_plazo.convert_official_holidays(OFFICIAL_SAMPLE, 2026, date(2026, 1, 1))
            (Path(directory) / "feriados-2026.json").write_text(json.dumps(stale), encoding="utf-8")
            warnings = []
            holidays = calcular_plazo.load_holidays(2026, Path(directory), today=date(2026, 10, 7), download=offline, warnings=warnings)
            self.assertIn(date(2026, 1, 1), holidays)
            self.assertEqual(len(warnings), 1)

    def test_past_years_are_not_refreshed(self):
        def must_not_download(year):
            raise AssertionError("no debe descargar un año pasado ya guardado")

        with tempfile.TemporaryDirectory() as directory:
            old = calcular_plazo.convert_official_holidays(OFFICIAL_SAMPLE, 2026, date(2026, 1, 1))
            (Path(directory) / "feriados-2026.json").write_text(json.dumps(old), encoding="utf-8")
            calcular_plazo.load_holidays(2026, Path(directory), today=date(2027, 6, 1), download=must_not_download)


if __name__ == "__main__":
    unittest.main()
