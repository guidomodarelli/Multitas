"""A2 y A4. Los ensayos verifican controles de la revisión, no el mérito de una defensa real."""

import contextlib
import io
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from expediente import FIELDS, SOURCE, create_case, write_analysis
from motor.storage import digest
import estado_casos
import verificar_escritos


class RevisionIntegral(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.path, self.record = create_case(self.root)
        self.text = self.path.read_text(encoding="utf-8")

    def findings(self, text=None, **fields):
        self.path.write_text(text or self.text, encoding="utf-8")
        self.record["huella"] = digest(self.path)
        write_analysis(self.path.parent, self.record, {**FIELDS, **fields})
        return "\n".join(verificar_escritos.check_descargo(self.path, delivery=True)[0])

    def test_diferencias_y_ausencias_por_campo(self):
        for key in ("acta", "titular", "juzgado", "dominio", "fecha_hecho"):
            for value in ("", "otra lectura"):
                with self.subTest(key=key, value=value):
                    original = self.record["cotejo"][key]
                    self.record["cotejo"][key] = value
                    self.assertIn(key, self.findings())
                    self.record["cotejo"][key] = original
        for key in ("fecha_emision", "fecha_despacho", "fecha_notificacion"):
            with self.subTest(key=key):
                self.assertIn(key, self.findings(**{key: "2026-10-10"}))
        self.assertIn("autoridad", self.findings(autoridad="faltas", municipio="Ejemplo"))
        self.assertIn("Falta", self.findings(documento_competencia="otro.pdf"))

    def test_hallazgos_con_gravedad_ubicacion_y_accion_sin_datos_privados(self):
        private = "11122233"
        altered = self.text.replace("Texto sintético.", f"[COMPLETAR: domicilio reservado {private}]", 1)
        self.findings(altered)
        with contextlib.redirect_stdout(io.StringIO()) as output:
            code = verificar_escritos.main(["--entrega", str(self.path)])
        self.assertEqual(code, 1)
        self.assertIn("crítico · descargo.md · I", output.getvalue())
        self.assertIn("Completar o retirar", output.getvalue())
        for fragment in (private, "domicilio reservado", FIELDS["titular"]):
            self.assertNotIn(fragment, output.getvalue())

    def test_resolucion_de_las_tres_gravedades(self):
        for severity, state, reason, blocks in [
            ("critico", "pendiente", "", True),
            ("critico", "justificado", "no corregido", True),
            ("critico", "corregido", "se cotejó", False),
            ("importante", "justificado", "", True),
            ("importante", "justificado", "confirmado en página 1", False),
            ("menor", "sugerido", "", False),
        ]:
            with self.subTest(severity=severity, state=state, reason=reason):
                self.record["observaciones"] = [
                    dict(
                        gravedad=severity,
                        estado=state,
                        decision=reason,
                        evidencia="página 1",
                        consecuencia="revisar",
                    )
                ]
                self.assertEqual(bool(self.findings()), blocks)

    def test_pedidos_con_orden_y_condicion(self):
        text = self.text.replace("## X.", "## IX BIS. ALTERNATIVA\n\nFundamento de prueba.\n\n## X.")
        text = text.replace("formulado.", "formulado.\n2. En subsidio, solicito la alternativa.")
        alternative = dict(tipo="subsidiario", seccion="IX BIS", fundamento="Razón", defensa="prueba")
        self.record["pedidos"].append(alternative)
        self.assertIn("condición", self.findings(text))
        alternative["condicion"] = "Rechazo de la petición principal"
        self.assertEqual(self.findings(text), "")
        self.record["pedidos"].reverse()
        self.assertIn("principal sigue", self.findings(text))

    def test_umbrales_y_calendario_ausente(self):
        today = date(2026, 10, 5)
        write_analysis(
            self.path.parent,
            self.record,
            dict(FIELDS, fecha_notificacion="2026-10-01", vencimiento_descargo="2026-10-06"),
        )
        [case] = estado_casos.collect_cases(False, self.root / "juzgados")
        calendar = estado_casos.load_deadlines_module()
        business_days = estado_casos.make_business_day_counter(
            calendar.NonWorkingDays(holiday_loader=lambda year: {})
        )
        for threshold in (15, 10, 5, 3, 1):
            for difference in (threshold, threshold + 1):
                day = today
                while business_days(today, day) < difference:
                    day += timedelta(days=1)
                case["deadlines"] = [(day, "descargo")]
                self.assertEqual(
                    estado_casos.describe(case, today, business_days, threshold)[2], difference == threshold
                )

        def missing(year):
            raise calendar.MissingHolidaysError("sin calendario")

        unavailable = estado_casos.make_business_day_counter(calendar.NonWorkingDays(holiday_loader=missing))
        _, note, alert = estado_casos.describe(case, today, unavailable, 1, calendar.MissingHolidaysError)
        self.assertTrue(alert)
        self.assertIn("falta calendario", note)

    def test_fuente_pendiente_y_texto_sin_apoyo_impiden_entregar(self):
        source = self.record["fuentes"][0]
        source["estado"] = "fuente inaccesible"
        self.assertIn("pendiente de verificación", self.findings())
        source["estado"] = "verificada"
        source["texto"] = ""
        self.assertIn("sin datos", self.findings())
        source["texto"] = "Pasaje contrastado de prueba"
        self.assertEqual(self.findings(), "")

    def test_una_solicitud_puede_reunir_varias_defensas(self):
        self.record["defensas"].append(dict(self.record["defensas"][0], id="segunda"))
        self.assertIn("sin pedido", self.findings())
        self.record["pedidos"][0]["apoyos"] = ["segunda"]
        self.assertEqual(self.findings(), "")
        self.record["defensas"][1]["decision"] = "descartar"
        self.assertIn("descartada", self.findings())

    def test_pasaje_ausente_informa_articulo_sin_exponer_url(self):
        other = SOURCE.replace("28.", "29.")
        finding = self.findings()
        self.assertEqual(finding, "")
        finding = self.findings(self.text.replace("## X.", f"[Segundo pasaje]({other})\n\n## X."))
        self.assertIn("artículo 29", finding)
        self.assertNotIn(other, finding)

    def test_cita_literal_no_admite_cambios_de_numero_ni_alcance(self):
        source = self.record["fuentes"][0]
        source["texto"] = "No corresponde aplicar la medida por 30 días en la zona A."
        for wording in (
            "No corresponde aplicar la medida por 3 días en la zona A.",
            "No corresponde aplicar la medida por 30 días en la zona B.",
            "Corresponde aplicar la medida por 30 días en la zona A.",
        ):
            source["cita"] = wording
            self.assertIn("cita literal", self.findings(self.text.replace("Texto sintético.", wording, 1)))
        source["cita"] = source["texto"].replace("30 días", "30   días")
        self.assertEqual(self.findings(self.text.replace("Texto sintético.", source["texto"], 1)), "")

    def test_cargos_con_decisiones_y_solicitudes_separadas(self):
        record = self.record
        record["defensas"][0]["cargo"] = "semaforo"
        charge = dict(record["defensas"][0], id="C02", cargo="cinturon", prueba="fotograma", pagina=2)
        fields = dict(tipo_infraccion="semaforo,cinturon")
        self.assertIn("cada cargo", self.findings(**fields))
        record["defensas"].append(charge)
        record["pedidos"].append(dict(record["pedidos"][0], defensa="C02"))
        text = self.text.replace("formulado.", "formulado.\n2. Solicito examinar el segundo registro.")
        self.assertEqual(self.findings(text, **fields), "")
        charge["decision"] = "descartar"
        self.assertIn("descartada", self.findings(text, **fields))
        charge["decision"] = "incluir"
        record["pedidos"].pop()
        self.assertIn("sin pedido", self.findings(**fields))

    def test_fichas_por_familia_y_exclusion_por_falta_de_prueba(self):
        matrix = {
            "velocidad": ("V01", "serie distinta", "certificado compatible"),
            "semaforo": ("S01", "fase no visible", "secuencia inequívoca"),
            "estacionamiento": ("E01", "tramo diferente", "señal dentro del tramo"),
            "alcoholemia": ("A01", "hora discordante", "procedimiento documentado"),
            "vtv": ("V02", "vigencia documentada", "certificado de otra unidad"),
            "celular": ("C01", "imagen ambigua", "segundo registro nítido"),
            "cinturon": ("C02", "ocultamiento", "ocupante identificado"),
            "documentacion": ("D01", "pedido sin precisar", "requerimiento individualizado"),
        }
        for charge, (code, fact, objection) in matrix.items():
            with self.subTest(charge=charge):
                argument = self.record["defensas"][0]
                argument.update(cargo=charge, id=code, hecho=fact, objecion=objection, solidez="media")
                self.record["pedidos"][0]["defensa"] = code
                if charge == "velocidad":
                    self.record.update(control_equipo="contrastar la serie", senalizacion="no visible")
                self.assertEqual(self.findings(tipo_infraccion=charge), "")
                argument.update(solidez="insuficiente", motivo=objection)
                self.assertIn("carece de respaldo", self.findings(tipo_infraccion=charge))

    def test_certificado_localizado_impide_alegar_su_inexistencia(self):
        self.record.update(
            control_equipo={"estado": "compatible", "evidencia": "certificado individual"},
            senalizacion="cotejada",
        )
        self.record["defensas"][0].update(cargo="velocidad", supuesto="sin-verificacion")
        self.assertIn("certificado compatible", self.findings(tipo_infraccion="velocidad"))
        self.record["defensas"][0]["decision"] = "descartar"
        self.assertIn("descartada", self.findings(tipo_infraccion="velocidad"))
        self.record["pedidos"][0]["tipo"] = "tramite"
        self.assertEqual(self.findings(tipo_infraccion="velocidad"), "")
