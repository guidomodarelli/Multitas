"""Aceptación del aislamiento territorial y de la compatibilidad de instalaciones."""

import tempfile
import unittest
from pathlib import Path

from soporte import PROJECT_ROOT
from motor.storage import configuration, inside, read_json, workspace, write_json
from motor.territories import catalog, coverage, select

EVIDENCE = dict(
    territorio="ar-b",
    autoridad="jait",
    emisor="Emisor de ejemplo",
    juzgado="Juzgado sintético",
    tipo_infraccion="velocidad",
    documento_competencia="aviso.pdf",
    pagina_competencia=1,
    evidencia_competencia="Radicación documentada",
)


class TerritoryTest(unittest.TestCase):
    def test_reference_cases(self):
        modules = catalog()
        for case in read_json(PROJECT_ROOT / ".agents/territorios/ar-b/casos.json"):
            result = select(modules, {**EVIDENCE, **case, "tipo_infraccion": case["conducta"]})
            self.assertTrue(result.available)
            self.assertEqual(result.status, "compatible")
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
            for identifier in ("ar-prueba", "ar-otra"):
                path = root / "territorios" / identifier / "modulo.json"
                document = catalog()["ar-b"]
                document.update(
                    id=identifier,
                    estado="validado",
                    nombre="Ficticio",
                    alcances=[dict(autoridad=identifier, procedimiento="descargo", conductas=["test"])],
                )
                document["recursos"] = dict.fromkeys(document["recursos"], identifier + ".txt")
                (root / (identifier + ".txt")).write_text("Solo material ficticio", encoding="utf-8")
                write_json(path, document)
            modules = catalog(root)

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

    def test_disconnected_external_storage_never_falls_back(self):
        with tempfile.TemporaryDirectory() as directory:
            program = Path(directory) / "programa"
            data = Path(directory) / "privado"
            self.assertEqual(workspace(program).root, program)
            write_json(configuration(program), {"datos": str(data)})
            with self.assertRaisesRegex(ValueError, "inaccesibles"):
                workspace(program)
            (data / "juzgados").mkdir(parents=True)
            self.assertEqual(workspace(program).cases, data.resolve() / "juzgados")
            for invalid in ("../externo", "/raiz", "C:/archivo", "carpeta/CON.txt", "x:privado"):
                with self.assertRaises(ValueError):
                    inside(data, invalid)
