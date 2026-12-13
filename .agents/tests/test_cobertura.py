"""Cobertura territorial de CABA (#9) y de los 135 partidos bonaerenses (#10 y #37), con datos sintéticos."""

import copy
import json
import shutil
import tempfile
import unittest
from datetime import date
from pathlib import Path

from soporte import PROJECT_ROOT, load_script
from motor import municipios, ordenanzas
from motor.constants import CABA, PBA
from motor.dominios import for_territory
from motor.presentacion import instructions
from motor.storage import read_json, write_json
from motor.strategy import strategy_errors
from motor.review import check_petitions, delivery_findings
from motor.territories import case_domains, catalog, coverage, jurisdiction, select

calcular_plazo = load_script(".agents/skills/calcular-plazos/scripts/calcular_plazo.py", "calcular_plazo_cobertura")
estado_casos = load_script(".agents/scripts/estado_casos.py", "estado_casos_cobertura")
verificar_escritos = load_script(".agents/scripts/verificar_escritos.py", "verificar_escritos_cobertura")

PBA_FALTAS = dict(
    territorio=PBA,
    autoridad="faltas",
    emisor="Municipalidad de General Pueyrredón",
    juzgado="Juzgado de Faltas N° 1 de General Pueyrredón, Provincia de Buenos Aires",
    municipio="General Pueyrredón",
    tipo_infraccion="velocidad",
    documento_competencia="notificacion.pdf",
    pagina_competencia=1,
    evidencia_competencia="Citación ante el Juzgado de Faltas",
)
PBA_JAIT = dict(
    PBA_FALTAS,
    autoridad="jait",
    municipio="",
    sede="jait-mar-del-plata",
    emisor="Policía de Seguridad Vial, Provincia de Buenos Aires",
    juzgado="Juzgado Administrativo de Infracciones de Tránsito Provincial Mar del Plata",
    evidencia_competencia="Radicación ante el Juzgado Administrativo de Infracciones (Ley 13.927)",
)
CABA_UACF = dict(
    territorio=CABA,
    autoridad="uacf",
    sede="uacf-caba",
    procedimiento="audiencia",
    emisor="Gobierno de la Ciudad Autónoma de Buenos Aires",
    juzgado="Unidad Administrativa de Control de Faltas",
    tipo_infraccion="estacionamiento",
    documento_competencia="notificacion.pdf",
    pagina_competencia=2,
    evidencia_competencia="Citación ante el Controlador Administrativo de Faltas, Ley 1217",
)
FAKE_SOURCE = "https://normas.gba.gob.ar/documentos/sintetico.html"
ORDINANCE = dict(
    partido="06357",
    conducta="velocidad",
    organismo="Concejo Deliberante sintético",
    norma="Ordenanza sintética 1/2020",
    articulo="3",
    url=FAKE_SOURCE,
    texto="Velocidad máxima urbana de 40 km/h",
    vigencia_desde="2020-01-01",
    vigencia_hasta="2025-12-31",
    consulta="2026-12-13",
)
MODIFIED = dict(ORDINANCE, norma="Ordenanza sintética 9/2026", texto="Velocidad máxima urbana de 30 km/h", vigencia_desde="2026-01-01", vigencia_hasta=None)


def copy_resources(root):
    """Copia aislada de los recursos para probar retiros y suspensiones sin tocar el proyecto."""
    shutil.copytree(PROJECT_ROOT / ".agents" / "territorios", root / "territorios")
    for module in ("ar-b", "ar-c"):
        for path in read_json(root / "territorios" / module / "modulo.json")["recursos"].values():
            target = root / path
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(PROJECT_ROOT / ".agents" / path, target)
    return catalog(root)


class ReconocimientoDePartidos(unittest.TestCase):
    """#37, tarea 1: registro oficial de partidos y reconocimiento sin adjudicar competencia."""

    @classmethod
    def setUpClass(cls):
        cls.modules = catalog()
        cls.registry = cls.modules[PBA]["_partidos"]
        cls.organs = {item["id"]: item for item in cls.modules[PBA]["_organos"]["organos"]}

    def test_error_reproducido_municipio_inventado_no_habilita(self):
        result = coverage(self.modules, PBA, "faltas", "velocidad", "Municipio inventado")
        self.assertFalse(result.available)
        self.assertEqual(result.status, "documental")
        self.assertIn("Partido no identificado", result.reason)

    def test_registro_completo_135_partidos_una_sola_vez(self):
        partidos = self.registry["partidos"]
        self.assertEqual(len(partidos), 135)
        self.assertEqual(len({item["id"] for item in partidos}), 135)
        self.assertEqual(len({item["slug"] for item in partidos}), 135)
        for item in partidos:
            self.assertTrue(item["id"].startswith("06") and len(item["id"]) == 5)
            self.assertTrue(item["localidades"], item["nombre"])

    def test_cada_partido_se_reconoce_y_su_circuito_municipal_sigue_al_organo(self):
        """Parametrizado por partido: reconocimiento, estado del órgano y bloqueo de los no acreditados."""
        faltas = {item["partido"]: item for item in self.organs.values() if item["autoridad"] == "faltas"}
        self.assertEqual(len(faltas), 135)
        for item in self.registry["partidos"]:
            with self.subTest(partido=item["nombre"]):
                resolution = municipios.resolve(self.registry, item["nombre"], partido_only=True)
                self.assertEqual(resolution.partido, item["id"])
                organ = faltas[item["id"]]
                fields = dict(PBA_FALTAS, municipio=item["nombre"], juzgado=f"Juzgado de Faltas de {item['nombre']}")
                decision = select(self.modules, fields)
                ambiguous = municipios.resolve(self.registry, item["nombre"]).kind == municipios.AMBIGUOUS
                if organ["estado"] == "acreditado" and not ambiguous:
                    self.assertTrue(decision.available, decision.reason)
                    self.assertEqual((decision.partido, decision.organo), (item["id"], organ["id"]))
                    insufficient = select(self.modules, dict(fields, pagina_competencia=""))
                    self.assertFalse(insufficient.available)
                else:
                    self.assertFalse(decision.available)
                    self.assertEqual(decision.status, "documental")
                    if not ambiguous:
                        self.assertIn("sin acreditar", decision.reason)

    def test_mar_del_plata_vincula_general_pueyrredon_sin_adjudicar_competencia(self):
        resolution = municipios.resolve(self.registry, "Mar del Plata")
        self.assertEqual(resolution.kind, municipios.BY_LOCALITY)
        self.assertEqual(resolution.names, ("General Pueyrredón",))
        self.assertIn("No acredita", resolution.reason)
        for variant in ("General Pueyrredon", "Gral. Pueyrredón", "General Pueyrredón"):
            self.assertEqual(municipios.resolve(self.registry, variant).partido, resolution.partido)
        without_evidence = dict(PBA_FALTAS, municipio="Mar del Plata", juzgado="", evidencia_competencia="")
        self.assertFalse(select(self.modules, without_evidence).available)

    def test_nombres_ambiguos_o_desconocidos_quedan_en_analisis_documental(self):
        for name in ("Tortuguitas", "Malvinas Argentinas", "San Martín", "Buenos Aires", ""):
            with self.subTest(name=name):
                result = coverage(self.modules, PBA, "faltas", "velocidad", name)
                self.assertFalse(result.available)
                self.assertEqual(result.status, "documental")
        self.assertEqual(municipios.resolve(self.registry, "Tortuguitas").kind, municipios.AMBIGUOUS)

    def test_registro_rechaza_omisiones_y_variantes_cruzadas(self):
        broken = copy.deepcopy(self.registry)
        broken["partidos"].pop()
        with self.assertRaises(ValueError):
            municipios.validate(broken)
        crossed = copy.deepcopy(self.registry)
        crossed["partidos"][0]["variantes"].append(crossed["partidos"][1]["nombre"])
        with self.assertRaises(ValueError):
            municipios.validate(crossed)

    def test_registro_generado_desde_fuentes_sinteticas(self):
        tool = load_script(".agents/scripts/registro_partidos.py", "registro_partidos_prueba")
        html = '<div id="esquinatodos">' + "".join(
            f'<div title="{name}"> <input onclick="openCity(event, \'p{index}\', \'a\')"></div>'
            for index, name in enumerate(("Nueve de Julio", "Azul"))
        ) + "owl-carousel" + "".join(f'<div id="p{index}"><a href="https://sitio{index}.gob.ar">x</a></div>' for index in range(2))
        directory = tool.parse_directory(html)
        self.assertEqual([item["nombre"] for item in directory], ["Nueve de Julio", "Azul"])
        departments = [{"id": "06588", "nombre": "9 de Julio"}, {"id": "06049", "nombre": "Azul"}]
        with self.assertRaisesRegex(ValueError, "135"):
            tool.build(directory, departments, [], "2026-12-13")
        with self.assertRaisesRegex(ValueError, "repetido"):
            tool.build(directory * 2, departments, [], "2026-12-13")


class OrganosYProcedimientos(unittest.TestCase):
    """#10 y #37: mismo lugar con órganos distintos, circuitos provinciales y presentación."""

    @classmethod
    def setUpClass(cls):
        cls.modules = catalog()

    def test_mismo_lugar_juzgado_municipal_y_provincial_conservan_su_organo(self):
        municipal = select(self.modules, PBA_FALTAS)
        provincial = select(self.modules, dict(PBA_JAIT, municipio="General Pueyrredón"))
        self.assertTrue(municipal.available and provincial.available)
        self.assertEqual(municipal.organo, "faltas-general-pueyrredon")
        self.assertEqual(provincial.organo, "jait-mar-del-plata")
        mixed = select(self.modules, dict(PBA_FALTAS, autoridad_acta="faltas", autoridad_notificacion="jait"))
        self.assertFalse(mixed.available)
        self.assertIn("autoridades distintas", mixed.reason)

    def test_circuito_provincial_no_exige_municipio_pero_si_sede_acreditada(self):
        self.assertTrue(select(self.modules, PBA_JAIT).available)
        self.assertFalse(select(self.modules, dict(PBA_JAIT, sede="jait-inventada")).available)
        self.assertFalse(select(self.modules, dict(PBA_JAIT, municipio="Municipio inventado")).available)
        assigned = {item["id"]: item for item in self.modules[PBA]["_organos"]["organos"]}["jait-mar-del-plata"]
        self.assertIn("06357", assigned["partidos_asignados"])

    def test_instrucciones_de_presentacion_separadas_y_sin_envio(self):
        municipal = instructions(PBA_FALTAS, self.modules)
        self.assertTrue(municipal["disponible"])
        self.assertIn("correo electrónico", municipal["canales"][0])
        self.assertIn("no envía", municipal["aviso"])
        self.assertIn("constancia", municipal["sin_acreditar"])
        provincial = instructions(PBA_JAIT, self.modules)
        self.assertTrue(provincial["fuente"].startswith("https://www.gba.gob.ar/"))
        blocked = instructions(dict(PBA_FALTAS, municipio="Municipio inventado"), self.modules)
        self.assertFalse(blocked["disponible"])

    def test_cada_organo_acreditado_tiene_canal_con_fuente_oficial(self):
        from urllib.parse import urlparse

        def official(url):
            return (urlparse(url).hostname or "").endswith((".gob.ar", ".gov.ar"))

        for territory in (PBA, CABA):
            for organ in self.modules[territory]["_organos"]["organos"]:
                if organ["estado"] != "acreditado":
                    continue
                with self.subTest(organo=organ["id"]):
                    channel = organ.get("presentacion", {})
                    self.assertTrue(channel.get("canales"), "sin canal acreditado")
                    self.assertTrue(official(channel["fuente"]), channel["fuente"])
                    for source in channel.get("fuentes", []):
                        self.assertTrue(official(source["url"]), source["url"])
                        self.assertTrue(source["texto"].strip())

    def test_sin_canal_acreditado_queda_en_analisis_documental(self):
        decision = select(self.modules, dict(PBA_FALTAS, municipio="Baradero", juzgado="Juzgado de Faltas de Baradero"))
        self.assertFalse(decision.available)
        self.assertIn("Sin canal de presentación acreditado", decision.reason)

    def test_instrucciones_incluyen_la_base_legal_comun_y_lo_publicado_por_el_juzgado(self):
        result = instructions(dict(PBA_FALTAS, municipio="San Pedro", juzgado="Juzgado de Faltas de San Pedro"), self.modules)
        self.assertTrue(result["disponible"])
        self.assertIn("Mitre 1995", result["canales"][0])
        self.assertIn("Ley 13.927, art. 35, inc. g", result["base_legal"]["norma"])
        self.assertIn("constancia", result["sin_acreditar"])

    def test_datos_de_otro_tramite_se_muestran_aparte_con_advertencia(self):
        # Las fichas de San Miguel son de actas por ordenanzas: su plazo de 5 días se muestra, pero no como requisito acreditado.
        for municipio in ("San Miguel", "Tigre", "San Nicolás"):
            with self.subTest(municipio=municipio):
                result = instructions(dict(PBA_FALTAS, municipio=municipio, juzgado=f"Juzgado de Faltas de {municipio}"), self.modules)
                self.assertTrue(result["disponible"])
                self.assertIn("adjuntos", result["sin_acreditar"])
                self.assertIn("adjuntos", result["sin_confirmar"])
                self.assertIn("advertencia", result["sin_confirmar"])
                self.assertNotIn("5 días", json.dumps({key: value for key, value in result.items() if key != "sin_confirmar"}, ensure_ascii=False))
        san_miguel = instructions(dict(PBA_FALTAS, municipio="San Miguel", juzgado="Juzgado de Faltas de San Miguel"), self.modules)
        self.assertIn("Presentarse dentro de los 5 días hábiles de recibida el acta", san_miguel["sin_confirmar"]["requisitos"])

    def test_ningun_dato_oficial_de_presentacion_se_descarta(self):
        # Decisión del titular: un dato de contacto o de otro trámite queda como opción sin confirmar, nunca se borra.
        published = {
            "faltas-vicente-lopez": "tribunal.faltas@vicentelopez.gov.ar",
            "faltas-dolores": "2245508233",
            "faltas-lobos": "2227 612387",
            "faltas-lanus": "Box Mesa General de Entradas del CAV",
            "faltas-pinamar": "Avenida Shaw N° 87",
            "faltas-san-fernando": "Turnos Juzgado de Faltas",
        }
        organs = {organ["id"]: organ for organ in self.modules[PBA]["_organos"]["organos"]}
        for organ_id, text in published.items():
            with self.subTest(organo=organ_id):
                channel = organs[organ_id]["presentacion"]
                shown = channel.get("canales", []) + channel.get("sin_confirmar", {}).get("canales", [])
                self.assertTrue(any(text in item for item in shown), text)

    def test_canales_son_solo_medios_para_presentar_el_descargo(self):
        import re

        other_use = re.compile(r"no dice (que|expresamente)|no para descargos|solo consulta|consultas de multas|libre deuda|"
                               r"si necesitás ayuda|delegaciones|acreditar documentación|host NO oficial", re.I)
        for organ in self.modules[PBA]["_organos"]["organos"]:
            for channel in organ.get("presentacion", {}).get("canales", []):
                with self.subTest(organo=organ["id"]):
                    self.assertIsNone(other_use.search(channel), channel)
        contact = re.compile(r"@|whatsapp", re.I)
        filing = re.compile(r"descargo|por escrito|escritos|audiencia", re.I)
        for organ in self.modules[PBA]["_organos"]["organos"]:
            for channel in organ.get("presentacion", {}).get("canales", []):
                if contact.search(channel):
                    with self.subTest(organo=organ["id"], contacto=channel[:60]):
                        self.assertRegex(channel, filing)
        lezama = instructions(dict(PBA_FALTAS, municipio="Lezama", juzgado="Juzgado de Faltas de Lezama"), self.modules)
        self.assertEqual(lezama["canales"], ["Presencial en Hipólito Yrigoyen 311, tel. (02242)-432694"])
        self.assertIn("juzgadofaltaslezama@gmail.com", " ".join(lezama["sin_confirmar"]["canales"]))
        self.assertIn("confirmarlos con el juzgado", lezama["sin_confirmar"]["advertencia"])
        result = instructions(dict(PBA_FALTAS, municipio="Vicente López", juzgado="Tribunal de Faltas de Vicente López"), self.modules)
        self.assertEqual(result["canales"], ["Presencial en el Tribunal de Faltas, Pelliza 1401, Vicente López"])
        self.assertIn("También en la Municipalidad (Av. Maipú 2609) o delegaciones", result["sin_confirmar"]["canales"])

    def test_registro_de_equipo_favorable_y_desfavorable(self):
        review = {
            "defensas": [
                dict(id="d1", cargo="velocidad", hecho="h", pagina=1, prueba="p", objecion="o", solidez="media",
                     decision="incluir", motivo="m", seccion="V", fuente=FAKE_SOURCE, supuesto="sin-verificacion")
            ],
            "fuentes": [{"url": FAKE_SOURCE}],
            "pedidos": [{"defensa": "d1"}],
            "senalizacion": {"estado": "sin-dato"},
        }
        text = "## V. Fundamentos"
        favorable_to_defense = dict(review, control_equipo={"estado": "vencido"})
        self.assertEqual(list(strategy_errors(text, {"tipo_infraccion": "velocidad"}, favorable_to_defense)), [])
        adverse = dict(review, control_equipo={"estado": "compatible"})
        self.assertIn(
            "Hay un certificado compatible. Descartar la alegación de verificación inexistente.",
            list(strategy_errors(text, {"tipo_infraccion": "velocidad"}, adverse)),
        )


class Ordenanzas(unittest.TestCase):
    """#37, tarea 2: cotejo por partido, conducta y fecha, con suspensión acotada."""

    def test_version_aplicable_por_fecha_y_sin_completar_con_otro_partido(self):
        entries = ordenanzas.validate([ORDINANCE, MODIFIED])
        self.assertEqual(ordenanzas.applicable(entries, "06357", "velocidad", date(2024, 5, 1))[0]["norma"], ORDINANCE["norma"])
        self.assertEqual(ordenanzas.applicable(entries, "06357", "velocidad", date(2026, 5, 1))[0]["norma"], MODIFIED["norma"])
        entry, reason = ordenanzas.applicable(entries, "06441", "velocidad", date(2026, 5, 1))
        self.assertIsNone(entry)
        self.assertIn("No hay una norma local", reason)
        overlapping = dict(MODIFIED, vigencia_desde="2025-06-01")
        self.assertIsNone(ordenanzas.applicable([ORDINANCE, overlapping], "06357", "velocidad", date(2025, 7, 1))[0])
        with self.assertRaises(ValueError):
            ordenanzas.validate([dict(ORDINANCE, url="http://inseguro")])

    def test_cotejo_favorable_texto_distinto_y_fuente_caida(self):
        page = "<p>Artículo 3: Velocidad máxima urbana de 30 km/h</p>"

        def offline(url):
            raise OSError("sin conexión")

        self.assertEqual(ordenanzas.verify(MODIFIED, lambda url: page).estado, ordenanzas.VERIFIED)
        self.assertEqual(ordenanzas.verify(ORDINANCE, lambda url: page).estado, ordenanzas.DIFFERENT)
        self.assertEqual(ordenanzas.verify(MODIFIED, offline).estado, ordenanzas.UNREACHABLE)
        missing = ordenanzas.check_case([MODIFIED], "06357", "velocidad", date(2019, 1, 1), lambda url: page)
        self.assertEqual(missing.estado, ordenanzas.NOT_FOUND)

    def test_suspension_afecta_solo_la_combinacion_y_se_levanta_al_verificar(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            copy_resources(root)
            path = root / "territorios/ar-b/organos.json"
            failed = ordenanzas.Check("06357", "velocidad", ordenanzas.UNREACHABLE, "Fuente inaccesible.", "Ordenanza sintética")
            write_json(path, ordenanzas.apply_suspensions(read_json(path), [failed]))
            modules = catalog(root)
            speed = select(modules, PBA_FALTAS)
            self.assertFalse(speed.available)
            self.assertEqual(speed.status, "suspendido")
            self.assertTrue(select(modules, dict(PBA_FALTAS, tipo_infraccion="semaforo")).available)
            self.assertTrue(select(modules, dict(PBA_FALTAS, municipio="La Plata", juzgado="Juzgado de Faltas N° 4 de La Plata")).available)
            recovered = ordenanzas.Check("06357", "velocidad", ordenanzas.VERIFIED, "Texto cotejado.")
            write_json(path, ordenanzas.apply_suspensions(read_json(path), [recovered]))
            self.assertTrue(select(catalog(root), PBA_FALTAS).available)


class Calendarios(unittest.TestCase):
    """#37, tarea 3, y #9: asuetos por sede y calendario propio de la Ciudad."""

    def setUp(self):
        holidays = calcular_plazo.load_holidays(2026)
        self.loader = lambda year: holidays if year == 2026 else {}

    def calendar(self, office):
        return calcular_plazo.NonWorkingDays((), self.loader, office=office)

    def test_dos_sedes_misma_fecha_inicial_calendarios_distintos(self):
        start = date(2026, 11, 16)
        la_plata = calcular_plazo.compute_deadline(start, 3, "habiles", self.calendar("jait-la-plata"))[0]
        azul = calcular_plazo.compute_deadline(start, 3, "habiles", self.calendar("jait-azul"))[0]
        general = calcular_plazo.compute_deadline(start, 3, "habiles", self.calendar("general"))[0]
        self.assertEqual((la_plata, azul, general), (date(2026, 11, 20), date(2026, 11, 19), date(2026, 11, 19)))

    def test_aviso_de_cierre_sin_confirmar_no_corre_el_plazo_y_queda_como_salvedad(self):
        start = date(2026, 12, 14)
        azul = calcular_plazo.compute_deadline(start, 3, "habiles", self.calendar("jait-azul"))[0]
        self.assertEqual(azul, date(2026, 12, 17))
        self.assertNotIn(date(2026, 12, 16), self.calendar("jait-azul").extra_excluded)
        pending = calcular_plazo.unconfirmed_closures("jait-azul")
        self.assertIn(date(2026, 12, 16), pending)
        self.assertIn("confirmar", pending[date(2026, 12, 16)])

    def test_mismo_calendario_en_ambos_tramos_y_exclusion_solo_de_la_sede(self):
        calendar = self.calendar("jait-la-plata")
        scenarios = calcular_plazo.compare_pba(date(2026, 11, 10), None, calendar)
        business = [row for row in scenarios if row[0] == "habiles"][0]
        second = calcular_plazo.compute_deadline(business[1], 15, "habiles", calendar)[0]
        self.assertEqual(second, business[2])
        self.assertIn(date(2026, 11, 19), calendar.extra_excluded)
        self.assertNotIn(date(2026, 11, 19), self.calendar("jait-azul").extra_excluded)
        self.assertIn("asueto provincial", calendar.extra_excluded[date(2026, 11, 19)])

    def test_sede_sin_registro_o_con_fuente_invalida_no_se_supone(self):
        with self.assertRaises(ValueError):
            self.calendar("jait-inexistente")

    def test_ciudad_no_usa_el_calendario_bonaerense(self):
        control, limits = calcular_plazo.city_control(date(2026, 12, 1))
        self.assertEqual(control, date(2027, 1, 10))
        self.assertTrue(any("5 días" in limit for limit in limits))
        self.assertNotIn("ar-c", read_json(PROJECT_ROOT / ".agents/skills/calcular-plazos/references/asuetos-pba.json"))


class Ciudad(unittest.TestCase):
    """#9: selección por órgano, procedimientos distintos y validador propio."""

    @classmethod
    def setUpClass(cls):
        cls.modules = catalog()

    def test_acta_de_ciudad_con_titular_de_provincia_y_supuesto_inverso(self):
        city = dict(CABA_UACF, domicilio_titular="Quilmes, Provincia de Buenos Aires", dominio="AA000AA")
        decision = select(self.modules, city)
        self.assertTrue(decision.available)
        self.assertEqual(decision.module, CABA)
        self.assertFalse(select(self.modules, dict(city, territorio=PBA)).available)
        province = dict(PBA_FALTAS, domicilio_titular="Palermo, Ciudad Autónoma de Buenos Aires")
        self.assertEqual(select(self.modules, province).module, PBA)
        wrong = select(self.modules, dict(province, territorio=CABA, autoridad="uacf", sede="uacf-caba", procedimiento="audiencia"))
        self.assertFalse(wrong.available)
        self.assertIn("Provincia de Buenos Aires", wrong.reason)

    def test_documento_que_solo_dice_buenos_aires_pide_aclaracion(self):
        vague = dict(CABA_UACF, emisor="Buenos Aires", juzgado="Juzgado de tránsito", evidencia_competencia="Buenos Aires")
        territory, reason = jurisdiction(vague)
        self.assertEqual(territory, "")
        self.assertIn("Pedir la notificación", reason)
        self.assertFalse(select(self.modules, vague).available)
        both = dict(CABA_UACF, evidencia_competencia="Juzgado de Faltas de la Provincia de Buenos Aires y Controlador Administrativo")
        self.assertIn("la Ciudad y la Provincia", select(self.modules, both).reason)

    def test_dos_procedimientos_para_la_misma_conducta(self):
        hearing = instructions(CABA_UACF, self.modules)
        self.assertTrue(hearing["disponible"])
        self.assertIn("50 %", hearing["advertencia"])
        self.assertEqual(hearing["organo"], "Unidad Administrativa de Control de Faltas")
        judicial = dict(CABA_UACF, autoridad="pcyf", sede="pcyf-caba", procedimiento="juzgamiento",
                        juzgado="Justicia Penal, Contravencional y de Faltas")
        result = select(self.modules, judicial)
        self.assertFalse(result.available)
        self.assertIn("Fuera de alcance", result.reason)
        self.assertFalse(instructions(judicial, self.modules)["disponible"])

    def offered_combinations(self):
        """Todas las combinaciones que el catálogo habilita para redactar, derivadas de los registros."""
        combinations = []
        for scope in self.modules[CABA]["alcances"]:
            if scope.get("estado", self.modules[CABA]["estado"]) == "validado":
                combinations += [dict(CABA_UACF, tipo_infraccion=charge) for charge in scope["conductas"]]
        registry = {item["id"]: item for item in self.modules[PBA]["_partidos"]["partidos"]}
        charges = {scope["autoridad"]: scope["conductas"] for scope in self.modules[PBA]["alcances"]}
        for organ in self.modules[PBA]["_organos"]["organos"]:
            if organ["estado"] != "acreditado":
                continue
            if organ["autoridad"] == "jait":
                base = dict(PBA_JAIT, sede=organ["id"], juzgado=organ["nombre"])
            else:
                name = registry[organ["partido"]]["nombre"]
                if municipios.resolve(self.modules[PBA]["_partidos"], name).kind == municipios.AMBIGUOUS:
                    continue
                base = dict(PBA_FALTAS, municipio=name, juzgado=f"Juzgado de Faltas de {name}")
            combinations += [dict(base, tipo_infraccion=charge) for charge in charges[organ["autoridad"]]]
        return combinations

    def test_combinaciones_ofrecidas_suficiente_e_impedimento_critico(self):
        offered = self.offered_combinations()
        self.assertGreater(len(offered), 700)
        impediments = {
            "otra jurisdicción": lambda fields: dict(fields, territorio=PBA if fields["territorio"] == CABA else CABA),
            "dato contradictorio": lambda fields: dict(fields, conflicto_competencia="acta y aviso difieren"),
            "página sin identificar": lambda fields: dict(fields, pagina_competencia="primera"),
            "falta el órgano": lambda fields: dict(fields, juzgado=""),
        }
        for fields in offered:
            with self.subTest(territorio=fields["territorio"], organo=fields.get("municipio") or fields.get("sede"), conducta=fields["tipo_infraccion"]):
                self.assertTrue(select(self.modules, fields).available, select(self.modules, fields).reason)
                for name, change in impediments.items():
                    self.assertFalse(select(self.modules, change(fields)).available, name)
        speed = select(self.modules, dict(CABA_UACF, tipo_infraccion="velocidad"))
        self.assertFalse(speed.available)
        self.assertIn("cinemómetros", speed.reason)

    def test_combinaciones_ofrecidas_con_fecha_limite_y_fuente_indisponible(self):
        """Cada combinación ofrecida: un plazo vencido o sin confirmar se alerta y una fuente caída la suspende sola."""
        offered = self.offered_combinations()
        today = date(2026, 12, 13)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for index, fields in enumerate(offered):
                common = dict(fields, esquema=1, alcance="descargo", estado="en-preparacion", etapa="analisis",
                              fecha_notificacion="2026-10-01")
                cases = {
                    "vencido": dict(common, vencimiento_descargo="2026-11-02"),
                    "sin-confirmar": dict(common, observaciones="plazo sin confirmar: falta la citacion posterior"),
                }
                for name, front in cases.items():
                    folder = root / f"c{index}-{name}" / "ejemplo-ana" / f"00-000-{index:08d}-0"
                    folder.mkdir(parents=True)
                    lines = "\n".join(f"{key}: {value}" for key, value in front.items())
                    (folder / "analisis.md").write_text(f"---\n{lines}\n---\n", encoding="utf-8")
            results = {case["relative"].split("/")[0]: case for case in estado_casos.collect_cases(True, root)}
        self.assertEqual(len(results), 2 * len(offered))
        for index, fields in enumerate(offered):
            label = dict(territorio=fields["territorio"], organo=fields.get("municipio") or fields.get("sede"), conducta=fields["tipo_infraccion"])
            with self.subTest(impedimento="fecha límite", **label):
                expired = results[f"c{index}-vencido"]
                self.assertEqual(expired["issues"], [])
                _, line, urgent = estado_casos.describe(expired, today, None)
                self.assertIn("VENCIDO · descargo venció el 02/11/2026", line)
                self.assertTrue(urgent)
                _, line, urgent = estado_casos.describe(results[f"c{index}-sin-confirmar"], today, None)
                self.assertIn("SIN FECHA", line)
                self.assertTrue(urgent)
            with self.subTest(impedimento="fuente indisponible", **label):
                decision = select(self.modules, fields)
                registry = self.modules[fields["territorio"]]["_organos"]
                down = ordenanzas.Check(decision.organo, fields["tipo_infraccion"], ordenanzas.UNREACHABLE, "Fuente oficial sin respuesta.")
                ordenanzas.apply_suspensions(registry, [down])
                try:
                    suspended = select(self.modules, fields)
                    self.assertFalse(suspended.available)
                    self.assertEqual(suspended.status, "suspendido")
                finally:
                    restored = ordenanzas.Check(decision.organo, fields["tipo_infraccion"], ordenanzas.VERIFIED, "Texto cotejado.")
                    ordenanzas.apply_suspensions(registry, [restored])
                self.assertTrue(select(self.modules, fields).available)

    def test_casos_de_referencia_de_ambos_modulos(self):
        for module, base in ((PBA, PBA_FALTAS), (CABA, CABA_UACF)):
            for case in read_json(PROJECT_ROOT / f".agents/territorios/{module}/casos.json"):
                fields = dict(base, **{key: value for key, value in case.items() if key not in ("conducta", "esperado", "notificacion")})
                fields["tipo_infraccion"] = case["conducta"]
                if case["autoridad"] == "jait":
                    fields.update(emisor=PBA_JAIT["emisor"], juzgado="Juzgado Administrativo de Infracciones La Plata", evidencia_competencia=PBA_JAIT["evidencia_competencia"])
                with self.subTest(module=module, case=case):
                    self.assertEqual(select(self.modules, fields).available, case["esperado"])


BRIEF_CABA = """**SR./SRA. CONTROLADOR/A ADMINISTRATIVO/A DE FALTAS**

**UNIDAD ADMINISTRATIVA DE CONTROL DE FALTAS – CIUDAD AUTÓNOMA DE BUENOS AIRES**

**S/D**

Por la presente, yo, Ana Ejemplo, DNI 00.000.000, en el acta de infracción número {acta}, constituyo domicilio legal en Calle Ficticia 123, CABA y dirección electrónica en ana@example.com, me presento y digo:

## I. OBJETO

Formulo descargo.

## II. HECHOS

Hechos sintéticos.

## III. FUNDAMENTOS

Según el [artículo 15 de la Ley 1217]({url}), corresponde el archivo.

## IV. PRUEBA

Documental.

## V. PETITORIO

1. Solicito el archivo de las actuaciones.

Saludo a Ud. atentamente.
"""
URL_1217 = "https://juristeca.jusbaires.gob.ar/compilacion-normativa-juristeca/ley-1217/#:~:text=Disponer%20el%20archivo%20administrativo"


class Validadores(unittest.TestCase):
    """#9: selección explícita del validador y aislamiento del control bonaerense."""

    def write_case(self, root, front, brief):
        folder = root / "uacf-caba" / "ejemplo-ana" / "00-000-00000001-0"
        folder.mkdir(parents=True)
        lines = "\n".join(f"{key}: {value}" for key, value in front.items())
        (folder / "analisis.md").write_text(f"---\n{lines}\n---\n\n## Fuentes normativas verificadas\n\n| Ley 1217 | {URL_1217} |\n", encoding="utf-8")
        path = folder / "descargo.md"
        path.write_text(brief.format(acta=folder.name, url=URL_1217), encoding="utf-8")
        return path

    def test_escrito_de_ciudad_con_su_validador_y_sin_formulas_bonaerenses(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_case(Path(directory), CABA_UACF, BRIEF_CABA)
            self.assertEqual(verificar_escritos.formal_check(path), ([], []))
            text = path.read_text(encoding="utf-8")
            path.write_text(
                text.replace("constituyo domicilio legal en Calle Ficticia 123, CABA y ", "")
                .replace("## III. FUNDAMENTOS", "## III. FUNDAMENTOS\n\nLey 13.927 y SEÑOR JUEZ ADMINISTRATIVO DE INFRACCIONES"),
                encoding="utf-8",
            )
            problems = " ".join(verificar_escritos.formal_check(path)[0])
            self.assertIn("domicilio legal", problems)
            self.assertIn("Ley 13.927", problems)
            self.assertIn("destinatario bonaerense", problems)

    def test_caso_nuevo_incompleto_no_cae_en_el_control_historico(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_case(Path(directory), {"esquema": 1, "alcance": "descargo"}, BRIEF_CABA)
            problems, _ = verificar_escritos.formal_check(path)
            self.assertEqual(len(problems), 1)
            self.assertIn("Aclarar en conjunto", problems[0])
            self.assertNotIn("JUEZ ADMINISTRATIVO", problems[0])

    def test_dominios_por_jurisdiccion(self):
        self.assertIn("juristeca.jusbaires.gob.ar", for_territory(CABA))
        self.assertNotIn("normas.gba.gob.ar", for_territory(CABA))
        self.assertNotIn("juristeca.jusbaires.gob.ar", for_territory(PBA))
        self.assertEqual(for_territory(""), for_territory(PBA))
        self.assertNotIn("normas.gba.gob.ar", for_territory("ar-x"))


class HallazgosDeRevision(unittest.TestCase):
    """Regresiones de la revisión del PR #40: entrega, plazos, fuentes y sedes en la Ciudad y la Provincia."""

    def test_petitorio_de_la_ciudad_en_la_seccion_v_tambien_en_la_entrega(self):
        pedidos = [{"tipo": "principal", "seccion": "III", "fundamento": "Ley 1217, art. 15"}]
        text = BRIEF_CABA.format(acta="00-000-00000001-0", url=URL_1217)
        self.assertEqual(list(check_petitions(text, {"pedidos": pedidos}, CABA)), [])
        self.assertTrue(list(check_petitions(text, {"pedidos": pedidos}, PBA)))
        with tempfile.TemporaryDirectory() as directory:
            path = Validadores.write_case(self, Path(directory), dict(CABA_UACF, esquema=1, alcance="descargo"), BRIEF_CABA)
            analysis = path.with_name("analisis.md")
            analysis.write_text(analysis.read_text(encoding="utf-8") + "\n```revision\n" + __import__("json").dumps({"pedidos": pedidos}) + "\n```\n", encoding="utf-8")
            petition = [item for item in delivery_findings(path) if item.section in ("V", "X", "IX BIS")]
            self.assertEqual(petition, [])

    def test_vencimiento_registrado_de_la_ciudad_se_conserva_en_dias_corridos(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory) / "uacf-caba" / "ejemplo-ana" / "00-000-00000001-0"
            folder.mkdir(parents=True)
            front = dict(CABA_UACF, esquema=1, alcance="descargo", estado="en-preparacion", etapa="analisis",
                         fecha_notificacion="2026-12-01", vencimiento_pago_voluntario="2027-01-10")
            lines = "\n".join(f"{key}: {value}" for key, value in front.items())
            (folder / "analisis.md").write_text(f"---\n{lines}\n---\n", encoding="utf-8")
            [case] = estado_casos.collect_cases(False, Path(directory))
            self.assertEqual(case["deadlines"], [(date(2027, 1, 10), "pago voluntario")])
            self.assertNotIn("Alcance identificado.", case["issues"])
            _, line, urgent = estado_casos.describe(case, date(2027, 1, 10), None)
            self.assertIn("HOY", line)
            _, line, urgent = estado_casos.describe(case, date(2027, 1, 2), None)
            self.assertIn("quedan 8 días corridos", line)
            self.assertFalse(urgent)

    def test_sitio_del_municipio_acreditado_admitido_para_ordenanzas(self):
        modules = catalog()
        chaves = dict(PBA_FALTAS, municipio="Adolfo Gonzales Chaves", emisor="Municipalidad de Adolfo Gonzales Chaves, Provincia de Buenos Aires",
                      juzgado="Juzgado de Faltas de Adolfo Gonzales Chaves")
        self.assertTrue(select(modules, chaves).available)
        self.assertIn("gonzaleschaves.gob.ar", case_domains(modules, chaves))
        self.assertNotIn("gonzaleschaves.gob.ar", for_territory(PBA))
        self.assertNotIn("gonzaleschaves.gob.ar", case_domains(modules, dict(chaves, municipio="Municipio inventado")))
        self.assertEqual(case_domains(modules, CABA_UACF), for_territory(CABA))

    def test_autoridad_elegida_distinta_de_la_documentada_queda_documental(self):
        modules = catalog()
        documented = dict(PBA_JAIT, autoridad_acta="jait", autoridad_notificacion="jait")
        self.assertTrue(select(modules, documented).available)
        wrong = dict(documented, autoridad="faltas", municipio="General Pueyrredón")
        decision = select(modules, wrong)
        self.assertFalse(decision.available)
        self.assertIn("no coincide con la que indican", decision.reason)
        self.assertFalse(instructions(wrong, modules)["disponible"])

    def test_sede_provincial_con_asiento_en_la_ciudad_sigue_siendo_provincial(self):
        lomas = dict(PBA_JAIT, sede="jait-lomas-de-zamora", juzgado="Juzgado Provincial Lomas de Zamora (asiento CABA)")
        self.assertEqual(jurisdiction(lomas)[0], PBA)
        self.assertTrue(select(catalog(), lomas).available)
        caba = dict(CABA_UACF, juzgado="Unidad Administrativa de Control de Faltas (sede CABA)")
        self.assertEqual(jurisdiction(caba)[0], CABA)


FULL_CABA = """**SR./SRA. CONTROLADOR/A ADMINISTRATIVO/A DE FALTAS**

**UNIDAD ADMINISTRATIVA DE CONTROL DE FALTAS – CIUDAD AUTÓNOMA DE BUENOS AIRES**

**S/D**

Por la presente, yo, Ana Ejemplo, DNI {dni}, en el acta de infracción número {acta}, constituyo domicilio legal en Calle Ficticia 456, CABA y dirección electrónica en ana@example.com, me presento y digo:

## I. OBJETO

Formulo descargo ante la Unidad Administrativa de Control de Faltas.

## II. HECHOS

El acta atribuye al dominio ZZ000ZZ un estacionamiento prohibido el 03/11/2026.

## III. FUNDAMENTOS

Según el [artículo 15 de la Ley 1217]({url}), corresponde el archivo.

## IV. PRUEBA

Documental.

## V. PETITORIO

1. Solicito el archivo de las actuaciones.

Saludo a Ud. atentamente.
"""


def write_full_caba_case(root, dni="00.000.000"):
    """Expediente sintético de la Ciudad completo, con cotejo y segunda lectura, listo para la entrega."""
    import json
    from motor.storage import digest

    acta = "00-000-00000001-0"
    folder = root / "juzgados" / "uacf-caba" / "ejemplo-ana" / acta
    folder.mkdir(parents=True)
    notice = folder / "notificacion.pdf"
    notice.write_bytes(b"%PDF-1.4 sintetico")
    path = folder / "descargo.md"
    path.write_text(FULL_CABA.format(acta=acta, url=URL_1217, dni=dni), encoding="utf-8")
    fields = dict(CABA_UACF, esquema=1, alcance="descargo", estado="en-preparacion", etapa="revision", acta=acta,
                  titular="Ana Ejemplo", dominio="ZZ000ZZ", fecha_hecho="2026-11-03")
    identity = {key: fields[key] for key in ("acta", "titular", "dominio", "juzgado", "fecha_hecho")}
    review = {
        "huella": digest(path), "documentos": {notice.name: digest(notice)}, "cotejo": identity,
        "pedidos": [{"tipo": "principal", "seccion": "III", "defensa": "requisitos", "fundamento": "Ley 1217, art. 15"}],
        "fuentes": [dict(norma="Ley 1217", articulo="15", cuerpo="principal", version="texto consolidado",
                         consulta="2026-12-13", url=URL_1217, texto="Disponer el archivo administrativo", criterio="Archivo")],
        "defensas": [dict(id="requisitos", cargo="estacionamiento", hecho="acta sin funcionario", pagina=1, prueba="acta",
                          objecion="la foto alcanza", solidez="alta", decision="incluir", motivo="requisito legal",
                          seccion="III", fuente=URL_1217)],
        "observaciones": [], "conclusion": "Escrito apto para la audiencia",
    }
    lines = "\n".join(f"{key}: {value}" for key, value in fields.items())
    (folder / "analisis.md").write_text(
        f"---\n{lines}\n---\n## Fuentes normativas verificadas\n\n| Norma | Artículos | Fuente oficial |\n|---|---|---|\n"
        f"| Ley 1217 | 15 | {URL_1217} |\n\n```revision\n{json.dumps(review, ensure_ascii=False)}\n```\n",
        encoding="utf-8",
    )
    return path


class EntregaDeLaCiudad(unittest.TestCase):
    """Ronda 1 de la revisión del PR #40: recorrido completo de entrega de un escrito de la Ciudad."""

    def test_escrito_completo_de_la_ciudad_pasa_la_entrega(self):
        with tempfile.TemporaryDirectory() as directory:
            path = write_full_caba_case(Path(directory))
            self.assertEqual(verificar_escritos.formal_check(path), ([], []))
            self.assertEqual([str(item) for item in delivery_findings(path)], [])

    def test_escrito_bajo_una_carpeta_enlazada_pasa_la_entrega(self):
        # En macOS la carpeta temporal está bajo /var, un enlace a /private/var; en Windows puede llegar con nombre corto.
        with tempfile.TemporaryDirectory() as directory:
            real = Path(directory) / "real"
            real.mkdir()
            link = Path(directory) / "enlace"
            try:
                link.symlink_to(real, target_is_directory=True)
            except OSError as error:
                self.skipTest(f"El sistema no permite crear enlaces: {error}")
            path = write_full_caba_case(link)
            self.assertEqual([str(item) for item in delivery_findings(path)], [])

    def test_escrito_completo_de_la_ciudad_se_exporta_sin_borrador(self):
        from motor.exports import closing_blocks, export, pdf_engine
        from lxml import html

        with tempfile.TemporaryDirectory() as directory:
            path = write_full_caba_case(Path(directory))
            for format_name in ("pdf", "docx"):
                result = export(path.parent, format_name)
                self.assertEqual(result["pendientes"], [])
                self.assertEqual(result["archivo"], f"descargo.{format_name}")
            root = html.fragment_fromstring(pdf_engine().render_html(path.read_text(encoding="utf-8")), create_parent="main")
            self.assertEqual(closing_blocks(root), ["Saludo a Ud. atentamente."])

    def test_cierre_partido_entre_paginas_se_sigue_rechazando(self):
        import pymupdf
        from lxml import html
        from motor.exports import validate

        root = html.fragment_fromstring(
            "<ol><li>Pido el archivo.</li></ol><p>A la espera de una resolución favorable a lo solicitado.</p>"
            "<p>Saludo a Ud. Atentamente</p>", create_parent="main")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "partido.pdf"
            with pymupdf.open() as document:
                document.new_page().insert_text((72, 72), "1. Pido el archivo. A la espera de una resolución favorable a lo solicitado.")
                document.new_page().insert_text((72, 72), "Saludo a Ud. Atentamente")
                document.save(output)
            with self.assertRaisesRegex(ValueError, "cierre quedó dividido"):
                validate(output, root)

    def test_analisis_sin_saludo_no_exige_cierre_en_la_ultima_pagina(self):
        import pymupdf
        from lxml import html
        from motor.exports import validate

        root = html.fragment_fromstring(
            "<ul><li>Nota interna.</li></ul><p>Fuente uno verificada.</p><p>Fuente dos verificada.</p>", create_parent="main")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "analisis.pdf"
            with pymupdf.open() as document:
                document.new_page().insert_text((72, 72), "Nota interna. Fuente uno verificada.")
                document.new_page().insert_text((72, 72), "Fuente dos verificada.")
                document.save(output)
            self.assertEqual(validate(output, root), 0)

    def test_sin_domicilio_legal_la_entrega_lo_exige(self):
        with tempfile.TemporaryDirectory() as directory:
            path = write_full_caba_case(Path(directory))
            text = path.read_text(encoding="utf-8").replace("constituyo domicilio legal en", "con domicilio en")
            path.write_text(text, encoding="utf-8")
            self.assertIn("Verificar el domicilio legal.", [item.reason for item in delivery_findings(path)])

    def test_identificadores_con_digitos_de_normas_provinciales_no_son_citas(self):
        with tempfile.TemporaryDirectory() as directory:
            path = write_full_caba_case(Path(directory), dni="30139270")
            self.assertEqual(verificar_escritos.formal_check(path), ([], []))
            path.write_text(path.read_text(encoding="utf-8").replace("Documental.", "Documental. Ley 13.927 y Decreto-Ley 8751/77."), encoding="utf-8")
            problems = " ".join(verificar_escritos.formal_check(path)[0])
            self.assertIn("Ley 13.927", problems)
            self.assertIn("Decreto-Ley 8751/77", problems)

    def test_plazo_de_recurso_de_la_ciudad_no_se_cuenta_en_dias_corridos(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory) / "uacf-caba" / "ejemplo-ana" / "00-000-00000001-0"
            folder.mkdir(parents=True)
            front = dict(CABA_UACF, esquema=1, alcance="descargo", estado="en-recurso", etapa="analisis",
                         fecha_notificacion_resolucion="2026-12-11", vencimiento_recurso="2026-12-18")
            lines = "\n".join(f"{key}: {value}" for key, value in front.items())
            (folder / "analisis.md").write_text(f"---\n{lines}\n---\n", encoding="utf-8")
            [case] = estado_casos.collect_cases(False, Path(directory))
            self.assertFalse(case["calendar_days"])
            self.assertIn(estado_casos.UNVERIFIED_LOCAL_COMPUTATION, case["issues"])
            _, line, urgent = estado_casos.describe(case, date(2026, 12, 11), None)
            self.assertTrue(urgent)
            self.assertIn("sin cómputo local acreditado", line)


class LoteMixtoYRetiro(unittest.TestCase):
    """#9 y #37: lote CABA/PBA en ambos órdenes y retiro de una combinación sin perder expedientes."""

    def test_lote_mixto_en_ambos_ordenes_no_cruza_recursos(self):
        modules = catalog()
        batch = [("caba", CABA_UACF), ("faltas", PBA_FALTAS), ("jait", PBA_JAIT), ("caba-semaforo", dict(CABA_UACF, tipo_infraccion="semaforo"))]

        def run(items):
            results = {}
            for name, fields in items:
                decision = select(modules, fields)
                module = modules[decision.module]
                results[name] = (decision, module["recursos"]["plantilla"], module["recursos"]["calendarios"], tuple(for_territory(decision.module)))
            return results

        forward, backward = run(batch), run(list(reversed(batch)))
        self.assertEqual(forward, backward)
        self.assertNotEqual(forward["caba"][1:], forward["faltas"][1:])
        self.assertTrue(forward["caba"][1].startswith("territorios/ar-c/"))
        self.assertFalse(forward["faltas"][1].startswith("territorios/ar-c/"))

    def test_retiro_de_una_combinacion_conserva_el_acceso_a_expedientes_previos(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            copy_resources(root)
            path = root / "territorios/ar-c/modulo.json"
            document = read_json(path)
            document["alcances"][0]["conductas"] = ["estacionamiento"]
            write_json(path, document)
            modules = catalog(root)
            self.assertFalse(select(modules, dict(CABA_UACF, tipo_infraccion="semaforo")).available)
            self.assertTrue(select(modules, CABA_UACF).available)
            case = Validadores().write_case(root / "juzgados", dict(CABA_UACF, tipo_infraccion="semaforo"), BRIEF_CABA)
            self.assertTrue(case.is_file() and (case.parent / "analisis.md").is_file())
            self.assertIn("semaforo", case.with_name("analisis.md").read_text(encoding="utf-8"))


class PautaJuridica(unittest.TestCase):
    """#39: la revisión de las fuentes es del agente, aprobada por el titular, nunca de un abogado."""

    PHRASE = "Revisión documental automatizada del agente aprobada por el titular (issue #39)"

    def test_cada_registro_identifica_la_revision_del_agente(self):
        import json

        territories = PROJECT_ROOT / ".agents" / "territorios"
        records = {
            "ar-b/modulo.json": json.loads((territories / "ar-b" / "modulo.json").read_text(encoding="utf-8"))["revision"]["responsable"],
            "ar-b/organos.json": json.loads((territories / "ar-b" / "organos.json").read_text(encoding="utf-8"))["responsable"],
            "ar-c/modulo.json": json.loads((territories / "ar-c" / "modulo.json").read_text(encoding="utf-8"))["revision"]["responsable"],
            "ar-c/organos.json": json.loads((territories / "ar-c" / "organos.json").read_text(encoding="utf-8"))["responsable"],
        }
        for name, responsible in records.items():
            with self.subTest(registro=name):
                self.assertEqual(responsible, self.PHRASE)
        for name in ("ar-c/fuentes.md",):
            text = (territories / name).read_text(encoding="utf-8")
            self.assertIn(self.PHRASE, text)
            self.assertIn("No es un dictamen de abogado", text)
        self.assertIn(self.PHRASE, (PROJECT_ROOT / ".agents" / "docs" / "cobertura.md").read_text(encoding="utf-8"))


class MatrizDeCobertura(unittest.TestCase):
    """#10: matriz publicada al día y prioridad de ampliación sin datos de demanda inventados."""

    def setUp(self):
        self.matrix = load_script(".agents/scripts/matriz_cobertura.py", "matriz_cobertura_prueba")
        self.modules = catalog()

    def test_prioridad_cubre_cada_organo_sin_habilitar_una_sola_vez(self):
        rows, _ = self.matrix.province_rows(self.modules[PBA])
        pending = sorted(row["partido"] for row in rows if not row["estado"].startswith("validada"))
        tiers = self.matrix.expansion_priority(rows)
        listed = sorted(row["partido"] for group in tiers.values() for row in group)
        self.assertEqual(listed, pending)
        self.assertEqual(len(listed), len(set(listed)))
        self.assertIn("No hay datos de demanda registrados", self.matrix.render(self.modules))

    def test_matriz_publicada_coincide_con_la_generada(self):
        published = (PROJECT_ROOT / ".agents/docs/cobertura.md").read_text(encoding="utf-8")
        self.assertEqual(published, self.matrix.render(self.modules))
