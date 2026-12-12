"""Proveedor local sin conexión a pasarelas ni dinero real. Solo genera eventos firmados de ensayo."""

import hashlib
import hmac
import json
import secrets
import sqlite3
from contextlib import closing

ACCOUNT = "comercio-de-ensayo"
PAYMENT_STATES = {"pendiente", "rechazado", "acreditado", "reembolsado", "contracargo", "baja"}
REVOKED = {"reembolsado", "contracargo", "baja"}


def canonical(payload):
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()


class Sandbox:
    """Mantener el comprobante del proveedor separado de la base de entrega."""

    def __init__(self, path, key):
        self.path = path
        self.key = key
        with closing(sqlite3.connect(path)) as database:
            database.execute(
                "CREATE TABLE IF NOT EXISTS cobros (id INTEGER PRIMARY KEY, referencia TEXT, evento TEXT)"
            )

    def sign(self, event):
        return hmac.new(self.key, canonical(event), hashlib.sha256).hexdigest()

    def simulate(self, order, status):
        if status not in PAYMENT_STATES:
            raise ValueError("Estado de prueba desconocido.")
        event = {
            "evento": secrets.token_hex(16),
            "referencia": order["id"],
            "estado": status,
            "importe": order["importe"],
            "moneda": order["moneda"],
            "cuenta": ACCOUNT,
        }
        with closing(sqlite3.connect(self.path)) as database, database:
            cursor = database.execute(
                "INSERT INTO cobros(referencia, evento) VALUES (?,?)", (order["id"], json.dumps(event))
            )
            event["secuencia"] = cursor.lastrowid
        return event, self.sign(event)

    def latest(self, reference):
        with closing(sqlite3.connect(self.path)) as database:
            row = database.execute(
                "SELECT id,evento FROM cobros WHERE referencia=? ORDER BY id DESC LIMIT 1", (reference,)
            ).fetchone()
        if row is None:
            return None
        return {**json.loads(row[1]), "secuencia": row[0]}

    def verify(self, event, signature):
        if not hmac.compare_digest(self.sign(event), signature):
            raise ValueError("La notificación no tiene una firma válida.")
        if event["cuenta"] != ACCOUNT or event["estado"] not in PAYMENT_STATES:
            raise ValueError("Revisá la cuenta y el estado del proveedor.")
