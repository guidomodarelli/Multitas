"""Ensayos de los criterios de A5 en raíces privadas descartables."""

import contextlib
from datetime import date, timedelta
import io
from pathlib import Path
import shutil
import tempfile
import unittest
from zipfile import ZipFile

from soporte import require_modules

require_modules("pymupdf", "cryptography", "lxml", "docx", "markdown")
from lxml import etree
from expediente import CASE, FIELDS, create_case, write_analysis
from motor.backups import backup, inventory, migrate, restore
from motor.events import revision
from motor.exports import export, bundle
from motor.panel import Panel, case_id
from motor.review import approve, current_approval, export_warnings
from motor.storage import digest, read_front_matter, workspace, write_json
import estado_casos


class DatosIntegrales(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.program = self.root / "origen"
        self.path, self.record = create_case(self.program)
        self.folder = self.path.parent
        self.space = workspace(self.program)
        self.target = self.root / "área privada"
        self.copy = self.root / "cifrada"
        self.secret = "contraseña exclusiva del ensayo"
        self.panel = Panel(self.space)
        self.url = "/casos/" + case_id(CASE)

    def test_restauracion_abrir_muestra_y_regenerar_sin_perder_documentos(self):
        approve(self.path)
        first = export(self.folder, "pdf")
        second = export(self.folder, "docx")
        (self.folder / second["archivo"]).write_bytes(b"edicion individual")
        old = inventory(self.space)
        backup(self.space, self.copy, self.secret)
        restore(self.copy, self.target, self.secret)
        recovered = self.target / "juzgados" / CASE
        self.assertEqual(inventory(type(self.space)(self.target)), old)
        self.assertEqual(read_front_matter(recovered / "analisis.md")["acta"], FIELDS["acta"])
        self.assertTrue(current_approval(recovered))
        (recovered / first["archivo"]).unlink()
        for kind in ("pdf", "docx"):
            self.assertEqual(export(recovered, kind)["enlaces"], 1)
        self.assertEqual((recovered / second["archivo"]).read_bytes(), b"edicion individual")
        self.assertEqual(inventory(self.space), old)
        self.assertEqual(workspace(self.program), self.space)

    def test_interrupcion_antes_de_conmutar_y_reanudacion(self):
        original = inventory(self.space)
        backup(self.space, self.copy, self.secret)
        write_json(
            self.space.private / "migracion.json", {"destino": str(self.target), "respaldo": str(self.copy)}
        )
        partial = self.target / "juzgados" / CASE / "aviso.txt"
        partial.parent.mkdir(parents=True)
        partial.write_bytes(b"copia incompleta")
        with self.assertRaisesRegex(ValueError, "otros cambios"):
            migrate(self.program, self.target, self.copy, self.secret)
        self.assertEqual(workspace(self.program), self.space)
        self.assertEqual(inventory(self.space), original)
        self.assertEqual(partial.read_bytes(), b"copia incompleta")
        partial.unlink()
        migrate(self.program, self.target, self.copy, self.secret)
        self.assertEqual(inventory(workspace(self.program)), original)
        self.assertEqual(workspace(self.program).root, self.target)

    def test_referencia_compartida_rota_impide_activar_el_destino(self):
        index = self.space.private / "lotes/lote.json"
        write_json(
            index,
            dict(
                documentos=[
                    dict(destino="juzgados/" + CASE + "/ausente.pdf", sha256="0" * 64, asociaciones={CASE: [1]})
                ]
            ),
        )
        before = inventory(self.space)
        with self.assertRaisesRegex(ValueError, "referencia"):
            migrate(self.program, self.target, self.copy, self.secret)
        self.assertEqual(workspace(self.program), self.space)
        self.assertEqual(inventory(self.space), before)

    def test_duplicados_colisiones_ruta_larga_y_referencia_entre_actas(self):
        (self.folder / "foto ámbito.png").write_bytes(b"ejemplo")
        (self.folder / "imagen.png").write_bytes(b"ejemplo")
        other = CASE.replace("00000001-0", "00000002-0")
        (self.space.cases / other).mkdir(parents=True)
        (self.space.cases / other / "analisis.md").write_text("# Prueba", encoding="utf-8")
        index = self.space.private / "lotes/lote.json"
        write_json(
            index,
            dict(
                documentos=[
                    dict(
                        destino="juzgados/" + CASE + "/imagen.png",
                        sha256=digest(self.folder / "imagen.png"),
                        asociaciones={CASE: [1], other: [2]},
                    )
                ]
            ),
        )
        problem = self.folder / ("archivo" * 12 + ".pdf")
        problem.write_bytes(b"ruta larga")
        with self.assertRaisesRegex(ValueError, "larga"):
            migrate(self.program, self.target, self.copy, self.secret)
        problem.unlink()
        if not (self.folder / "IMAGEN.PNG").exists():
            case_collision = self.folder / "IMAGEN.PNG"
            case_collision.write_bytes(b"otro archivo")
            with self.assertRaisesRegex(ValueError, "Colisión"):
                migrate(self.program, self.target, self.copy, self.secret)
            case_collision.unlink()
        migrate(self.program, self.target, self.copy, self.secret)
        self.assertEqual(inventory(workspace(self.program)), inventory(self.space))

    def test_control_word_de_ambos_estados_de_enlace_y_aviso_de_edicion(self):
        for kind in ("pdf", "docx"):
            export(self.folder, kind)
        with ZipFile(self.folder / "descargo.docx") as archive:
            styles = etree.fromstring(archive.read("word/styles.xml"))
            for name in ("Hyperlink", "FollowedHyperlink"):
                [style] = styles.xpath(
                    '//*[local-name()="style" and @*[local-name()="styleId"]=$name]', name=name
                )
                self.assertEqual(style.xpath('.//*[local-name()="color"]/@*[local-name()="val"]'), ["000000"])
                self.assertEqual(style.xpath('.//*[local-name()="u"]/@*[local-name()="val"]'), ["none"])
        self.path.write_text(self.path.read_text(encoding="utf-8") + "Cambio de prueba.", encoding="utf-8")
        notices = " ".join(export_warnings(self.path))
        for kind in ("PDF", "DOCX"):
            self.assertIn(kind, notices)

    def test_zip_rechaza_un_documento_compartido_aunque_figure_como_individual(self):
        shared = self.folder / "varias.pdf"
        shared.write_bytes(b"original de varias personas")
        self.record["adjuntos_individuales"] = [shared.name]
        self.record["documentos"][shared.name] = digest(shared)
        write_analysis(self.folder, self.record)
        write_json(
            self.space.private / "lotes/lote.json",
            dict(
                documentos=[
                    dict(destino="juzgados/" + CASE + "/varias.pdf", asociaciones={CASE: [1], "otro": [2]})
                ]
            ),
        )
        name = export(self.folder, "pdf")["archivo"]
        with self.assertRaisesRegex(ValueError, "Adjunto"):
            bundle(self.folder, name, [shared.name], preview=False)

    def test_panel_de_versiones_actuaciones_y_estadisticas(self):
        view = self.panel.handle("GET", self.url, {})
        self.assertFalse(view["aprobado"])
        self.assertEqual(view["problemas"], [])
        approve(self.path)
        view = self.panel.handle("GET", self.url, {})
        self.assertTrue(view["aprobado"])
        self.assertEqual(view["huella"], digest(self.path))
        self.assertIn("notificación", view["accion"])
        pdf = self.panel.handle(
            "POST", self.url + "/exportaciones", {"formato": "pdf", "version": view["version"]}
        )
        self.assertEqual(pdf["archivo"], "descargo.pdf")
        committed = self.folder / "presentado.pdf"
        shutil.copyfile(self.folder / pdf["archivo"], committed)
        (self.folder / "cargo.pdf").write_bytes(b"constancia")
        (self.folder / "resolucion.pdf").write_bytes(b"resultado")

        def store(event):
            self.panel.handle(
                "POST", self.url + "/actuaciones", dict(version=revision(self.folder), evento=event)
            )

        document = dict(
            tipo="presentacion",
            medio="sede",
            fecha="2026-10-02",
            cargo="cargo.pdf",
            presentado="presentado.pdf",
        )
        store(document)
        store(document)
        result = dict(
            tipo="resolucion",
            fecha="2026-10-03",
            autoridad="Juzgado Demo",
            documento="resolucion.pdf",
            resultado="parcial",
            accion="obtener constancia",
            dispositivo="punto 1",
            planteos=[dict(id="prueba", pagina=1, resultado="omitido", pasaje="no se expidió")],
        )
        store(result)
        store(dict(tipo="recurso", fecha="2026-10-05", medio="sede", fundamento="ensayo", autoridad="Demo"))
        store(dict(result, fecha="2026-10-09", resultado="favorable"))
        self.assertEqual(len(self.panel.handle("GET", self.url, {})["actuaciones"]), 4)
        report = self.panel.handle(
            "GET",
            "/estadisticas",
            dict(
                persona="ana",
                juzgado="demo",
                cargo="otra",
                desde="2026-10-01",
                hasta="2026-10-05",
                resultado="favorable",
                acta="00000001",
            ),
        )
        self.assertEqual(report["total"], 1)
        self.assertEqual(report["conteos"]["resultado"], {"favorable": 1})
        self.assertEqual(report["conteos"]["planteos"], {"prueba · omitido": 1})
        self.assertEqual(self.panel.handle("GET", "/casos", dict(resultado="parcial"))["total"], 0)

    def test_mismo_listado_y_alertas_en_panel_y_terminal(self):
        original = estado_casos.CASES_DIRECTORY
        self.addCleanup(setattr, estado_casos, "CASES_DIRECTORY", original)
        estado_casos.CASES_DIRECTORY = self.space.cases
        with contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(
                estado_casos.main(
                    ["--hoy", date.today().isoformat(), "--todos", "--alertas", "--umbral", "10"]
                ),
                1,
            )
        report = self.panel.handle("GET", "/casos", {"alertas": "1", "umbral": "10"})
        self.assertEqual(report["total"], 1)
        self.assertIn(report["casos"][0]["accion"], output.getvalue())
        self.assertIn(report["casos"][0]["acta"], output.getvalue())

    def test_panel_y_terminal_conservan_la_salvedad_de_fechas_condicionales(self):
        note = "Fechas de control condicionales. Revisar la constancia pendiente."
        # Las dos referencias ya transcurrieron para que este control de presentación
        # no consulte calendarios por red ni dependa del cambio de año.
        today = date.today()
        payment = today - timedelta(days=8)
        defense = today - timedelta(days=1)
        coupon = today - timedelta(days=9)
        fields = dict(
            FIELDS,
            fecha_notificacion=(today - timedelta(days=15)).isoformat(),
            fecha_cupon=coupon.isoformat(),
            vencimiento_pago_voluntario=payment.isoformat(),
            vencimiento_descargo=defense.isoformat(),
            observaciones=note,
        )
        write_analysis(self.folder, self.record, fields)
        [case] = estado_casos.collect_cases(False, self.space.cases)
        _, line, _ = estado_casos.describe(case, today, None)
        [row] = self.panel.handle("GET", "/casos", {})["casos"]
        for message in (line, row["accion"]):
            self.assertEqual(message.count(note), 1)
            self.assertIn(payment.strftime("%d/%m/%Y"), message)
            self.assertIn(defense.strftime("%d/%m/%Y"), message)
            self.assertIn(coupon.isoformat(), message)

    def test_aptitud_de_lote_separa_pendientes_sin_exportar(self):
        from motor.review import batch_readiness

        valid = CASE
        draft = CASE.replace("00000001-0", "00000003-0")
        analysis = CASE.replace("00000001-0", "00000004-0")
        for name in (draft, analysis):
            folder = self.space.cases / name
            folder.mkdir(parents=True)
            scope = "analisis" if name == analysis else "descargo"
            write_analysis(folder, self.record, dict(FIELDS, alcance=scope))
        report = batch_readiness(self.space, [valid, draft, analysis, valid])
        self.assertEqual([row["estado"] for row in report], ["apto", "pendiente", "solo análisis"])
        self.assertFalse(report[0]["aprobado"])
        self.assertTrue(report[1]["motivos"])
        self.assertFalse(list(self.space.cases.rglob("*.pdf")))
        self.assertFalse(list(self.space.cases.rglob("*.docx")))

    def test_tabla_extensa_mantiene_las_filas_y_repite_encabezados_en_word(self):
        import pymupdf
        from expediente import SOURCE

        rows = ["# Prueba de paginación", "", "| Campo | Comprobación |", "|---|---|"]
        rows.extend(
            f"| Prueba {number:03} | Cotejo de la fila {number:03} en una tabla que ocupa varias páginas del análisis. |"
            for number in range(1, 91)
        )
        rows.extend(["", "## Texto posterior", "", f"Enlace a [ejemplo]({SOURCE})."])
        (self.folder / "analisis.md").write_text("\n".join(rows), encoding="utf-8")
        for format_name in ("docx", "pdf"):
            result = export(self.folder, format_name, source="analisis.md")
            self.assertEqual(result["enlaces"], 1)
        with pymupdf.open(self.folder / "analisis.pdf") as document:
            self.assertGreater(len(document), 1)
            self.assertTrue(all(page.get_text().strip() for page in document))
            self.assertIn("Texto posterior", document[-1].get_text())
        with ZipFile(self.folder / "analisis.docx") as archive:
            content = etree.fromstring(archive.read("word/document.xml"))
            table_rows = content.xpath('//*[local-name()="tr"]')
            self.assertEqual(len(table_rows), 91)
            self.assertEqual(len(content.xpath('//*[local-name()="tblHeader"]')), 1)
            for row in table_rows:
                self.assertTrue(row.xpath('.//*[local-name()="cantSplit"]'))
