"""Pago de ensayo, separación de permisos, habilitación y recuperación de acceso."""

import base64
import secrets
import tempfile
import unittest
from email import policy
from email.parser import BytesParser
from pathlib import Path

from soporte import require_modules

require_modules("cryptography")
import re

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from commerce.sandbox import canonical
from commerce.site import Operations, Site, pilot_catalog
from commerce.store import Store
from motor.storage import digest, write_json


class StoreTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        artifacts = root / "salida"
        artifacts.mkdir()
        self.artifact = artifacts / "Margen-1.6.1-windows-x64.exe"
        self.artifact.write_bytes(b"ensayo privado firmado")
        data = dict(
            version="1.6.1", plataforma="windows-x64", instalador=digest(self.artifact), paquete="0" * 64
        )
        key = Ed25519PrivateKey.generate()
        data["firma"] = base64.b64encode(key.sign(canonical(data))).decode()
        write_json(self.artifact.with_suffix(".json"), data)
        self.now = 1800000000
        self.modules = pilot_catalog()
        self.store = Store(
            root / "privado",
            self.modules,
            artifacts,
            base64.b64encode(key.public_key().public_bytes_raw()).decode(),
            "1.6.1",
            lambda: self.now,
        )
        self.site = Site(self.store)
        self.operator = Operations(self.store)
        self.values = dict(
            territorio="ar-ensayo",
            autoridad="demo",
            cargo="ejemplo",
            plataforma="windows-x64",
            oferta="individual-ensayo-v1",
            solicitud=secrets.token_hex(16),
            contacto="ana@ejemplo.test",
        )

    def place(self):
        result = self.site.handle("POST", "/orden", self.values)
        self.reference, self.owner = result["id"], result["acceso"]
        self.auth = dict(id=self.reference, propietario=self.owner)
        return result

    def state(self):
        return self.site.handle("POST", "/estado", self.auth)

    def simulate(self, state):
        return self.store.provider.simulate(self.state(), state)

    def test_scope_and_disabled_sales(self):
        from motor.territories import coverage

        for status in ("parcial", "suspendido", "pendiente", "compatible"):
            self.modules["ar-ensayo"]["estado"] = status
            view = self.store.options(self.values)
            self.assertEqual(view["estado"], coverage(self.modules, "ar-ensayo", "demo", "ejemplo").status)
            with self.assertRaises(ValueError):
                self.place()
        self.modules["ar-ensayo"]["estado"] = "validado"
        for changes in (
            dict(plataforma="otro"),
            dict(territorio="ar-c"),
            dict(territorio="ar-b", autoridad="jait", cargo="velocidad"),
        ):
            self.assertFalse(self.store.options(dict(self.values, **changes))["habilitado"])
        with self.assertRaises(FileNotFoundError):
            self.site.handle("GET", "/resumen", {})
        self.operator.handle("POST", "/pausa", dict(pausada=True))
        with self.assertRaises(ValueError):
            self.place()

    def test_idempotency_invalid_returns_and_late_confirmation(self):
        self.values["importe"] = 1
        self.assertEqual(self.place(), self.place())
        self.assertEqual(self.state()["importe"], 100000)
        with self.assertRaises(ValueError):
            self.site.handle("POST", "/enlace", dict(self.auth, estado="acreditado"))
        previous = self.simulate("rechazado")
        self.store.notify(*previous)
        self.assertEqual(self.state()["acceso"], "inactivo")
        event, signature = self.simulate("acreditado")
        for change in ({"importe": 55}, {"moneda": "USD"}, {"cuenta": "ajena"}):
            modified = {**event, **change}
            with self.assertRaises(ValueError):
                self.store.notify(modified, self.store.provider.sign(modified))
        with self.assertRaises(ValueError):
            self.store.notify(event, "sin-firma")
        self.store.reconcile(self.reference)
        self.assertEqual(self.state()["acceso"], "activo")
        self.assertFalse(self.store.notify(event, signature))
        self.assertFalse(self.store.notify(*previous))
        report = self.operator.handle("GET", "/resumen", {})
        self.assertEqual(len(report["ordenes"]), 1)
        self.assertEqual([event["total"] for event in report["eventos"] if event["evento"] == "entrega"], [1])
        self.assertNotIn(self.values["contacto"], str(report))

    def test_recovery_mail_failure_download_and_chargeback(self):
        self.place()
        self.store.outbox.rmdir()
        self.store.outbox.write_bytes(b"destino no disponible")
        self.store.notify(*self.simulate("acreditado"))
        self.assertEqual(self.state()["entrega"], "fallido")
        self.store.outbox.unlink()
        self.store.reconcile(self.reference)
        self.assertEqual(self.state()["entrega"], "enviado")
        token = self.store.grant(self.reference, self.owner)
        self.now += 901
        with self.assertRaises(ValueError):
            self.store.download(self.reference, self.owner, token)
        self.store.challenge(self.reference, self.values["contacto"])
        message = next(self.store.outbox.glob("*-codigo.eml")).read_bytes()
        content = BytesParser(policy=policy.default).parsebytes(message).get_content()
        code = re.search(r"\b\d{8}\b", content)[0]
        new_owner = self.store.recover(self.reference, code)
        with self.assertRaises(ValueError):
            self.state()
        with self.assertRaises(ValueError):
            self.store.recover(self.reference, code)
        self.owner = new_owner
        self.auth["propietario"] = new_owner
        token = self.store.grant(self.reference, self.owner)
        self.assertEqual(self.store.download(self.reference, self.owner, token), self.artifact)
        with self.assertRaises(ValueError):
            self.store.download(self.reference, self.owner, token)
        self.store.notify(*self.simulate("contracargo"))
        self.assertEqual(self.state()["acceso"], "revocado")
        self.assertFalse(self.store.notify(*self.simulate("acreditado")))
        with self.assertRaises(ValueError):
            self.store.grant(self.reference, self.owner)

    def test_cross_order_and_changed_artifact(self):
        original = self.place()
        self.values.update(contacto="otra@ejemplo.test", solicitud=secrets.token_hex(16))
        self.place()
        with self.assertRaises(ValueError):
            self.store.status(original["id"], self.owner)
        self.store.notify(*self.simulate("acreditado"))
        token = self.store.grant(self.reference, self.owner)
        self.artifact.write_bytes(b"alterado")
        with self.assertRaises(ValueError):
            self.store.download(self.reference, self.owner, token)
