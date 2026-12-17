"""Tests del cálculo de plazos y de la actualización de feriados (skill calcular-plazos)."""
import io
import json
from contextlib import redirect_stdout
import tempfile
import unittest
import urllib.error
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch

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


class LocalCalendarTest(unittest.TestCase):
    def setUp(self):
        self.received = date(2026, 10, 7)
        self.coupon = date(2026, 11, 17)
        reference = calcular_plazo.HOLIDAYS_DIRECTORY / "feriados-2026.json"
        holidays = json.loads(reference.read_text(encoding="utf-8"))["inhabiles"]
        self.years = {2026: {date.fromisoformat(item["fecha"]): item["motivo"] for item in holidays}}

    def calendar(self, office, extra=()):
        return calcular_plazo.NonWorkingDays(extra, self.years.__getitem__, office=office)

    def test_office_applies_to_both_stages_without_affecting_general_calendar(self):
        local = self.calendar("jait-la-plata")
        actual = calcular_plazo.compare_pba(self.received, self.coupon, local)
        self.assertEqual(actual, [
            ("habiles", date(2026, 11, 25), date(2026, 12, 18), "recepción"),
            ("habiles", self.coupon, date(2026, 12, 14), "cupón"),
            ("corridos", date(2026, 11, 6), date(2026, 11, 24), "recepción"),
            ("corridos", self.coupon, date(2026, 12, 2), "cupón"),
        ])
        general = calcular_plazo.compare_pba(self.received, None, self.calendar("general"))
        self.assertEqual(len(general), 2)
        self.assertEqual(general[0][1:3], (date(2026, 11, 24), date(2026, 12, 17)))
        self.assertEqual(general[1], actual[2])

    def test_local_holiday_is_dated_and_duplicate_exclusion_preserves_its_source(self):
        holiday = date(2026, 11, 19)
        local = self.calendar("jait-la-plata", [holiday])
        self.assertIn("516/2026", local.reason(holiday))
        self.assertTrue(self.calendar("general").is_business_day(holiday))
        self.assertNotIn(date(2027, 11, 19), local.extra_excluded)
        result, skipped, moved = calcular_plazo.compute_deadline(date(2026, 11, 18), 1, "corridos", local)
        self.assertEqual((result, len(skipped), moved), (date(2026, 11, 20), 1, True))

    def test_unrecognized_office_and_conflicting_dates_require_clarification(self):
        with self.assertRaisesRegex(ValueError, "calendario local"):
            self.calendar("jait-no-identificado")
        with self.assertRaisesRegex(ValueError, "anterior"):
            calcular_plazo.compare_pba(self.coupon, self.received, self.calendar("general"))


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


class DvePerfectionTest(unittest.TestCase):
    def setUp(self):
        self.calendar = calcular_plazo.NonWorkingDays(holiday_loader=lambda year: HOLIDAYS_2026)

    def test_next_business_day_from_weekday_and_weekend(self):
        for available, expected in (
            (date(2026, 8, 13), date(2026, 8, 14)),
            (date(2026, 8, 15), date(2026, 8, 18)),
        ):
            with self.subTest(available=available):
                self.assertEqual(calcular_plazo.dve_perfection(available, self.calendar), expected)

    def test_outage_of_24_hours_postpones_to_monday_or_next_business_day(self):
        outage = (datetime(2026, 8, 13, 15), datetime(2026, 8, 14, 15))
        self.assertEqual(
            calcular_plazo.dve_perfection(date(2026, 8, 13), self.calendar, outage),
            date(2026, 8, 18),
        )

    def test_short_outage_or_outage_after_perfection_does_not_postpone(self):
        for outage in (
            (datetime(2026, 8, 13, 15), datetime(2026, 8, 14, 14, 59)),
            (datetime(2026, 8, 14, 1), datetime(2026, 8, 15, 2)),
        ):
            with self.subTest(outage=outage):
                self.assertEqual(
                    calcular_plazo.dve_perfection(date(2026, 8, 13), self.calendar, outage),
                    date(2026, 8, 14),
                )

    def test_rehabilitation_on_monday_uses_the_following_monday(self):
        outage = (datetime(2026, 8, 13, 15), datetime(2026, 8, 17, 9))
        self.assertEqual(calcular_plazo.dve_perfection(date(2026, 8, 13), self.calendar, outage), date(2026, 8, 24))

    def test_cli_does_not_confirm_missing_high_or_conflicting_system_date(self):
        shared = ["--dve-disponibilidad", "13/08/2026", "--sede", "general"]
        corroborated = ["--dve-constancia", "--dve-alta", "10/08/2026", "--dve-fecha-sistema", "14/08/2026"]
        for evidence, expected in (
            ([], "falta acreditar el alta"),
            (corroborated, "Perfeccionamiento del DVE corroborado"),
            (corroborated[:-1] + ["18/08/2026"], "el cálculo difiere"),
            (corroborated + ["--dve-caida-pendiente"], "Fecha de control del DVE"),
        ):
            with self.subTest(evidence=evidence), patch.object(
                calcular_plazo, "load_holidays", return_value=HOLIDAYS_2026
            ), redirect_stdout(io.StringIO()) as output:
                self.assertEqual(calcular_plazo.main(shared + evidence), 0)
                self.assertIn(expected, output.getvalue())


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
