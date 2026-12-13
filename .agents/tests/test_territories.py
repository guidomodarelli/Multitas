"""Aceptación del aislamiento territorial y de la compatibilidad de instalaciones."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from soporte import PROJECT_ROOT, load_script, require_modules
from motor.storage import Workspace, configuration, digest, inside, read_json, workspace, write_json
from motor.territories import RESOURCE_KEYS, catalog, coverage, select

EVIDENCE = dict(
    territorio="ar-b",
    autoridad="jait",
    sede="jait-la-plata",
    emisor="Emisor de ejemplo, Provincia de Buenos Aires",
    juzgado="Juzgado Administrativo de Infracciones de Tránsito sintético",
    tipo_infraccion="velocidad",
    documento_competencia="aviso.pdf",
    pagina_competencia=1,
    evidencia_competencia="Radicación documentada",
)


def fictitious_modules(root):
    """Dar a cada jurisdicción un recurso distinto para detectar cruces al cambiar el orden."""
    for identifier in ("ar-prueba", "ar-otra"):
        path = root / "territorios" / identifier / "modulo.json"
        document = {key: value for key, value in catalog()["ar-b"].items() if not key.startswith("_")}
        document.update(
            id=identifier,
            estado="validado",
            nombre="Ficticio",
            alcances=[dict(autoridad=identifier, procedimiento="descargo", conductas=["test"])],
        )
        document["recursos"] = dict.fromkeys(RESOURCE_KEYS, identifier + ".txt")
        (root / (identifier + ".txt")).write_text("Fuente de " + identifier, encoding="utf-8")
        write_json(path, document)
    return catalog(root)


class TerritoryTest(unittest.TestCase):
    def test_reference_cases(self):
        modules = catalog()
        for case in read_json(PROJECT_ROOT / ".agents/territorios/ar-b/casos.json"):
            result = select(modules, {**EVIDENCE, **case, "tipo_infraccion": case["conducta"]})
            self.assertEqual(result.available, case["esperado"], case)
            if case["esperado"]:
                self.assertEqual(result.status, "validado")
                self.assertEqual(result.module, "ar-b")
        for changed in (
            {"territorio": "ar-c"},
            {"conflicto_normativo": "dos regímenes"},
            {"documento_competencia": ""},
            {"tipo_infraccion": "semaforo,desconocida"},
        ):
            self.assertFalse(select(modules, {**EVIDENCE, **changed}).available)

    def test_mixed_batch_reversible_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            modules = fictitious_modules(root)
            path = root / "territorios/ar-otra/modulo.json"
            document = read_json(path)

            def resolve(identifiers):
                return [
                    select(
                        modules,
                        dict(EVIDENCE, territorio=identifier, autoridad=identifier, tipo_infraccion="test"),
                    )
                    for identifier in identifiers
                ]

            results = resolve(modules)
            self.assertEqual(results, resolve(reversed(modules))[::-1])
            self.assertEqual({result.module for result in results}, set(modules))
            self.assertTrue(all(result.available and result.status == "validado" for result in results))
            self.assertFalse(coverage(modules, "ar-prueba", "ar-otra", "test").available)
            for status in ("suspendido", "parcial", "pendiente"):
                modules["ar-otra"]["estado"] = status
                self.assertFalse(coverage(modules, "ar-otra", "ar-otra", "test").available)
            for change in [
                dict(motor=999),
                dict(recursos={}),
                dict(id="ar-prueba"),
                dict(alcances=document["alcances"] * 2),
            ]:
                write_json(path, {**document, **change})
                with self.assertRaises(ValueError):
                    catalog(root)

    def test_lote_invertido_conserva_titular_fuente_y_firma_por_acta(self):
        require_modules("pymupdf")
        import pymupdf
        from motor.batches import inventory

        reader = load_script(".agents/skills/analizar-acta/scripts/extraer_acta.py", "lector_mixto")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            modules = fictitious_modules(root)
            samples = {
                "00-000-00000001-0": ("ar-prueba", "Ana Ejemplo", (255, 0, 0)),
                "00-000-00000002-0": ("ar-otra", "Eva Prueba", (0, 0, 255)),
            }
            originals = {}
            for number, (identifier, holder, color) in samples.items():
                document = root / (identifier + ".pdf")
                with pymupdf.open() as pdf:
                    page = pdf.new_page()
                    page.insert_text(
                        (50, 60),
                        f"ACTA DE INFRACCION {number}\nTitular: {holder}\nJuzgado {identifier}\nDominio: ZZ000ZZ",
                    )
                    stamp = pymupdf.Pixmap(pymupdf.csRGB, 46, 14, bytes(color) * (46 * 14), False)
                    page.insert_image(pymupdf.Rect(50, 150, 142, 178), pixmap=stamp)
                    pdf.save(document)
                originals[document] = digest(document)

            for order, paths in enumerate((list(originals), list(reversed(originals)))):
                space = Workspace(root / f"datos-{order}")
                report = inventory(space, "mixto", paths, allow_ocr=False)
                self.assertEqual(set(report["grupos"]), set(samples))
                for number, group in report["grupos"].items():
                    expected, holder, color = samples[number]
                    self.assertEqual(group["datos"]["titular"], [holder.upper()])
                    authority = group["datos"]["juzgado"][0]
                    identifier = authority.split()[-1].lower()
                    name = group["paginas"][0]["archivo"]
                    decision = select(
                        modules,
                        dict(
                            EVIDENCE,
                            territorio=identifier,
                            autoridad=identifier,
                            tipo_infraccion="test",
                            juzgado=authority,
                            documento_competencia=name,
                            evidencia_competencia=authority,
                        ),
                    )
                    self.assertEqual(decision.module, expected)
                    source = inside(root, modules[decision.module]["recursos"]["fuentes"])
                    self.assertEqual(source.read_text(encoding="utf-8"), "Fuente de " + expected)
                    original = inside(root, name)
                    output = space.private / number
                    with contextlib.redirect_stdout(io.StringIO()):
                        reader.extract_acta(original, output)
                    signature = pymupdf.Pixmap(str(output / "imagen-1-1.png"))
                    self.assertEqual(signature.samples, bytes(color) * (46 * 14))
                    self.assertEqual(digest(original), originals[original])

    def test_disconnected_external_storage_never_falls_back(self):
        with tempfile.TemporaryDirectory() as directory:
            program = Path(directory) / "programa"
            data = Path(directory) / "privado"
            program.mkdir()
            self.assertTrue(workspace(program).root.samefile(program))
            write_json(configuration(program), {"datos": str(data)})
            with self.assertRaisesRegex(ValueError, "inaccesibles"):
                workspace(program)
            (data / "juzgados").mkdir(parents=True)
            self.assertEqual(workspace(program).cases, data.resolve() / "juzgados")
            for invalid in ("../externo", "/raiz", "C:/archivo", "carpeta/CON.txt", "x:privado"):
                with self.assertRaises(ValueError):
                    inside(data, invalid)
