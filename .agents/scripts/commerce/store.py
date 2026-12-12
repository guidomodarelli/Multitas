"""Órdenes privadas, entrega reintentable y recuperación con prueba de titularidad."""

import hashlib
import hmac
import re
import secrets
import sqlite3
import time
from contextlib import closing, contextmanager
from datetime import date
from email.message import EmailMessage

from motor.storage import atomic_write, digest, read_json
from motor.territories import coverage
from motor.release import verify_signature
from .sandbox import REVOKED, Sandbox, canonical

INTERNAL = object()
TRIAL = "ar-ensayo"
OFFER = "individual-ensayo-v1"
PRICE_CENTS = 100000
CURRENCY = "ARS"
PRODUCT = "Margen · ensayo individual"
TTL = 15 * 60
MAX_ATTEMPTS = 5
RETENTION_DAYS = 30
CAMPAIGNS = {"directo", "reel-pba", "reel-caba", "demostracion"}
PLATFORMS = {"windows-x64", "linux-x64"}
CONTACT_PATTERN = re.compile(r"[A-Za-z0-9._+-]{1,64}@[A-Za-z0-9-]{1,40}\.test")
SCHEMA = """
CREATE TABLE IF NOT EXISTS ordenes(
 id TEXT PRIMARY KEY, solicitud TEXT UNIQUE, propietario TEXT, contacto TEXT, oferta TEXT, producto TEXT,
 version TEXT, plataforma TEXT, importe INTEGER, moneda TEXT, campana TEXT, creado INTEGER,
 pago TEXT DEFAULT 'pendiente', acceso TEXT DEFAULT 'inactivo', entrega TEXT DEFAULT 'pendiente',
 secuencia INTEGER DEFAULT 0, descarga TEXT, vence INTEGER, codigo TEXT, limite INTEGER,
 intentos INTEGER DEFAULT 0, solicitudes INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS notificaciones(evento TEXT PRIMARY KEY, orden TEXT, secuencia INTEGER);
CREATE TABLE IF NOT EXISTS visitas(dia TEXT, campana TEXT, evento TEXT, territorio TEXT, total INTEGER,
 PRIMARY KEY(dia,campana,evento,territorio));
CREATE TABLE IF NOT EXISTS interesados(contacto TEXT, territorio TEXT, creado INTEGER, PRIMARY KEY(contacto,territorio));
CREATE TABLE IF NOT EXISTS ajustes(id INTEGER PRIMARY KEY, pausada INTEGER);
INSERT OR IGNORE INTO ajustes VALUES(1,0);
"""


def fingerprint(value):
    return hashlib.sha256(value.encode()).hexdigest()


def campaign(value):
    return value if value in CAMPAIGNS else "directo"


def contact(value):
    if not CONTACT_PATTERN.fullmatch(value):
        raise ValueError("Usá un correo ficticio terminado en .test.")
    return value.casefold()


def artifact(folder, name, key, platform):
    info = read_json(folder / (name + ".json"))
    signature = info.pop("firma")
    import base64

    verify_signature(key, base64.b64decode(signature, validate=True), canonical(info))
    if info["plataforma"] != platform or name != f"Margen-{info['version']}-{platform}":
        raise ValueError("El instalador no coincide con la oferta solicitada.")
    installer = folder / (name + (".exe" if platform == "windows-x64" else ""))
    if installer.is_symlink() or digest(installer) != info["instalador"]:
        raise ValueError("No se pudo comprobar el instalador firmado.")
    return installer, info


class Store:
    """Solo una autoridad ficticia puede recorrer el pago, incluso si se amplía el catálogo."""

    def __init__(self, directory, modules, artifacts, key, version, clock=time.time):
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.directory = directory
        self.modules = modules
        self.artifacts = artifacts
        self.key = key
        self.version = version
        self.clock = clock
        self.outbox = directory / "buzon"
        self.outbox.mkdir(mode=0o700, exist_ok=True)
        secret_file = directory / "ensayo.clave"
        if not secret_file.exists():
            atomic_write(secret_file, secrets.token_bytes(32))
        self.secret = secret_file.read_bytes()
        self.provider = Sandbox(directory / "proveedor.sqlite", self.secret)
        with self.transaction() as database:
            database.executescript(SCHEMA)
            cutoff = int(self.clock()) - RETENTION_DAYS * 86400
            database.execute("DELETE FROM interesados WHERE creado < ?", (cutoff,))
            database.execute("DELETE FROM visitas WHERE dia < ?", (date.fromtimestamp(cutoff).isoformat(),))

    @contextmanager
    def transaction(self):
        with closing(sqlite3.connect(self.directory / "tienda.sqlite", timeout=15)) as database, database:
            database.row_factory = sqlite3.Row
            database.execute("BEGIN IMMEDIATE")
            yield database

    def metric(self, database, event, channel, territory=""):
        database.execute(
            """INSERT INTO visitas VALUES (?,?,?,?,1)
            ON CONFLICT(dia,campana,evento,territorio) DO UPDATE SET total=total+1""",
            (date.fromtimestamp(self.clock()).isoformat(), campaign(channel), event, territory),
        )

    def options(self, values, measure=True):
        territory = values["territorio"]
        decision = coverage(
            self.modules, territory, values["autoridad"], values["cargo"], values.get("municipio", "")
        )
        platform = values["plataforma"]
        with self.transaction() as database:
            paused = database.execute("SELECT pausada FROM ajustes").fetchone()[0]
            if measure:
                self.metric(
                    database,
                    "consulta",
                    values.get("campana"),
                    territory if territory in self.modules else "pendiente",
                )
        available = decision.sale and territory == TRIAL and not paused and platform in PLATFORMS
        return {
            "estado": decision.status,
            "motivo": decision.reason,
            "modulo": decision.version,
            "version": self.version,
            "plataforma": platform if platform in PLATFORMS else "incompatible",
            "oferta": OFFER,
            "importe": PRICE_CENTS,
            "moneda": CURRENCY,
            "habilitado": bool(available),
            "pausada": bool(paused),
        }

    def interested(self, values):
        if values.get("consentimiento") is not True:
            raise ValueError("El aviso requiere tu consentimiento.")
        territory = values["territorio"]
        if territory not in self.modules and territory not in ("ar-c", "otra"):
            raise ValueError("Seleccioná una zona de la lista.")
        with self.transaction() as database:
            cursor = database.execute(
                "INSERT OR IGNORE INTO interesados VALUES(?,?,?)",
                (contact(values["contacto"]), territory, int(self.clock())),
            )
            if cursor.rowcount:
                self.metric(database, "interes", values.get("campana"), territory)

    def token(self, purpose, reference, secret):
        return hmac.new(self.secret, f"{purpose}:{reference}:{secret}".encode(), hashlib.sha256).hexdigest()

    def order(self, values):
        options = self.options(values, False)
        if not options["habilitado"] or values["oferta"] != OFFER:
            raise ValueError("Esta prestación no está disponible. No se creó una compra.")
        request = values["solicitud"]
        if not re.fullmatch(r"[a-f0-9]{32,64}", request):
            raise ValueError("Volvé a iniciar el intento de compra.")
        email = contact(values["contacto"])
        platform = values["plataforma"]
        artifact(self.artifacts, f"Margen-{self.version}-{platform}", self.key, platform)
        with self.transaction() as database:
            if database.execute("SELECT pausada FROM ajustes").fetchone()[0]:
                raise ValueError("La prueba de compra está pausada.")
            prior = database.execute(
                "SELECT * FROM ordenes WHERE solicitud=?", (fingerprint(request),)
            ).fetchone()
            reference = prior["id"] if prior else secrets.token_hex(16)
            owner = self.token("propietario", reference, request)
            if prior:
                if (
                    prior["contacto"] != email
                    or prior["plataforma"] != platform
                    or prior["propietario"] != fingerprint(owner)
                ):
                    raise ValueError("Iniciá una solicitud nueva.")
            else:
                database.execute(
                    """INSERT INTO ordenes(id,solicitud,propietario,contacto,oferta,producto,version,
                               plataforma,importe,moneda,campana,creado) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (
                        reference,
                        fingerprint(request),
                        fingerprint(owner),
                        email,
                        OFFER,
                        PRODUCT,
                        self.version,
                        platform,
                        PRICE_CENTS,
                        CURRENCY,
                        campaign(values.get("campana")),
                        int(self.clock()),
                    ),
                )
                self.metric(database, "orden", values.get("campana"))
        return {"id": reference, "acceso": owner}

    def lookup(self, database, reference, owner=INTERNAL):
        order = database.execute("SELECT * FROM ordenes WHERE id=?", (reference,)).fetchone()
        if (
            not order
            or owner is not INTERNAL
            and (
                not isinstance(owner, str) or not hmac.compare_digest(order["propietario"], fingerprint(owner))
            )
        ):
            raise ValueError("No se pudo validar la titularidad de la orden.")
        return order

    def status(self, reference, owner):
        with self.transaction() as database:
            row = self.lookup(database, reference, owner)
            return {
                name: row[name]
                for name in ("id", "version", "pago", "acceso", "entrega", "importe", "moneda", "plataforma")
            }

    def notify(self, event, signature):
        """La página de retorno no interviene. Verificar además el estado vigente en el proveedor."""
        self.provider.verify(event, signature)
        reference = event["referencia"]
        with self.transaction() as database:
            order = self.lookup(database, reference)
            if event["importe"] != order["importe"] or event["moneda"] != order["moneda"]:
                raise ValueError("El pago difiere del importe de la orden.")
            if order["secuencia"] >= event["secuencia"]:
                return False
            if self.provider.latest(reference) != event:
                return False
            status = event["estado"]
            if order["pago"] in REVOKED or order["pago"] == "acreditado" and status not in REVOKED:
                return False
            database.execute(
                "INSERT INTO notificaciones VALUES(?,?,?)", (event["evento"], reference, event["secuencia"])
            )
            access = "activo" if status == "acreditado" else "revocado" if status in REVOKED else "inactivo"
            database.execute(
                "UPDATE ordenes SET secuencia=?,pago=?,acceso=?,descarga=NULL WHERE id=?",
                (event["secuencia"], status, access, reference),
            )
            self.metric(database, status, order["campana"])
        if status == "acreditado":
            self.send(reference)
        return True

    def reconcile(self, reference):
        event = self.provider.latest(reference)
        if event:
            self.notify(event, self.provider.sign(event))
        with self.transaction() as database:
            order = self.lookup(database, reference)
        if order["acceso"] == "activo" and order["entrega"] != "enviado":
            self.send(reference)

    def letter(self, order, subject, body, kind):
        message = EmailMessage()
        message["From"] = "soporte@margen.test"
        message["To"] = order["contacto"]
        message["Subject"] = subject
        message["Message-ID"] = f"<{kind}-{order['id']}@margen.test>"
        message.set_content(body)
        atomic_write(self.outbox / f"{order['id']}-{kind}.eml", message.as_bytes())

    def send(self, reference, resend=False):
        with self.transaction() as database:
            order = self.lookup(database, reference)
            if order["acceso"] != "activo":
                raise ValueError("No se puede enviar una orden sin acceso activo.")
            if not resend and order["entrega"] == "enviado":
                return
            try:
                self.letter(
                    order,
                    "Tu acceso de prueba a Margen",
                    f"Referencia {reference}\nVersión {order['version']} · {order['plataforma']}\n"
                    "Volvé a la tienda, elegí recuperar acceso y verificá tu correo. El instalador es privado. "
                    "Abrilo y elegí Instalar. Soporte de ensayo en soporte@margen.test. Sin valor fiscal.",
                    "compra",
                )
            except OSError:
                delivery = "fallido"
                self.metric(database, "error-envio", order["campana"])
            else:
                delivery = "enviado"
                self.metric(database, "reenvio" if resend else "entrega", order["campana"])
            database.execute("UPDATE ordenes SET entrega=? WHERE id=?", (delivery, reference))

    def grant(self, reference, owner):
        token = secrets.token_urlsafe(32)
        with self.transaction() as database:
            row = self.lookup(database, reference, owner)
            if row["acceso"] != "activo":
                raise ValueError("Esperá la acreditación del proveedor.")
            database.execute(
                "UPDATE ordenes SET descarga=?, vence=? WHERE id=?",
                (fingerprint(token), int(self.clock()) + TTL, reference),
            )
        return token

    def download(self, reference, owner, token):
        with self.transaction() as database:
            row = self.lookup(database, reference, owner)
            if (
                row["acceso"] != "activo"
                or not row["descarga"]
                or self.clock() >= row["vence"]
                or not hmac.compare_digest(fingerprint(token), row["descarga"])
            ):
                raise ValueError("Acceso vencido o inválido. Solicitá otra descarga.")
            path, _ = artifact(
                self.artifacts, f"Margen-{row['version']}-{row['plataforma']}", self.key, row["plataforma"]
            )
            database.execute("UPDATE ordenes SET descarga=NULL WHERE id=?", (reference,))
            self.metric(database, "descarga", row["campana"])
            return path

    def challenge(self, reference, email):
        with self.transaction() as database:
            order = self.lookup(database, reference)
            if order["contacto"] != contact(email) or order["acceso"] != "activo":
                return
            requests = order["solicitudes"] if (order["limite"] or 0) > self.clock() else 0
            if requests >= MAX_ATTEMPTS:
                return
            code = f"{secrets.randbelow(100000000):08d}"
            self.letter(
                order, "Recuperación de acceso", "Código de prueba " + code + ". Vence en 15 minutos.", "codigo"
            )
            database.execute(
                "UPDATE ordenes SET codigo=?,limite=?,intentos=0,solicitudes=? WHERE id=?",
                (self.token("codigo", reference, code), int(self.clock()) + TTL, requests + 1, reference),
            )

    def recover(self, reference, code):
        with self.transaction() as database:
            row = self.lookup(database, reference)
            if (
                row["acceso"] != "activo"
                or not row["codigo"]
                or self.clock() >= row["limite"]
                or row["intentos"] >= MAX_ATTEMPTS
            ):
                raise ValueError("Solicitá un código de recuperación nuevo.")
            if hmac.compare_digest(row["codigo"], self.token("codigo", reference, code)):
                owner = secrets.token_urlsafe(32)
                database.execute(
                    "UPDATE ordenes SET propietario=?, codigo=NULL, descarga=NULL WHERE id=?",
                    (fingerprint(owner), reference),
                )
                return owner
            database.execute("UPDATE ordenes SET intentos=intentos+1 WHERE id=?", (reference,))
        raise ValueError("Código no válido.")
