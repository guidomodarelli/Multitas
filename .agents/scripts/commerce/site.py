"""La simulación pública y la operación interna se abren en servidores locales separados."""

from motor.constants import RESOURCES
from motor.local_http import Download
from motor.territories import catalog
from .store import TRIAL, Store


def pilot_catalog():
    modules = catalog()
    modules[TRIAL] = {
        "nombre": "Área ficticia",
        "version": "0.0.1",
        "estado": "validado",
        "alcances": [{"autoridad": "demo", "procedimiento": "descargo", "conductas": ["ejemplo"]}],
    }
    return modules


def public_order(order):
    return {
        key: order[key]
        for key in ("id", "pago", "acceso", "entrega", "version", "plataforma", "importe", "moneda")
    }


class Site:
    public = RESOURCES / "tienda"
    assets = {"index.html", "site.css", "site.js"}

    def __init__(self, store: Store):
        self.store = store

    def handle(self, method, route, values):
        store = self.store
        if method != "POST":
            raise FileNotFoundError()
        if route == "/precio":
            from .store import PRICE_CENTS, CURRENCY

            return {"importe": PRICE_CENTS, "moneda": CURRENCY}
        if route == "/visita":
            with store.transaction() as database:
                store.metric(database, "visita", values.get("campana"))
            return {"registrada": True}
        if route == "/cobertura":
            return store.options(values)
        if route == "/avisos":
            store.interested(values)
            return {"registrado": True}
        if route == "/orden":
            return store.order(values)
        if route == "/recuperar":
            store.challenge(values["id"], values["contacto"])
            return {"mensaje": "Si la referencia coincide, buscá el código en el buzón local."}
        if route == "/verificar":
            return {"acceso": store.recover(values["id"], values["codigo"])}
        reference, owner = values["id"], values["propietario"]
        if not isinstance(owner, str) or not owner:
            raise ValueError("Comprobá tu acceso.")
        status = store.status(reference, owner)
        if route == "/estado":
            return status
        if route == "/simular":
            if values["estado"] not in {"pendiente", "rechazado", "acreditado"}:
                raise ValueError("Operación de prueba no admitida.")
            event, signature = store.provider.simulate(status, values["estado"])
            store.notify(event, signature)
            return store.status(reference, owner)
        if route == "/enlace":
            return {"enlace": store.grant(reference, owner)}
        if route == "/descargar":
            target = store.download(reference, owner, values["enlace"])
            return Download(target.name, target.read_bytes())
        raise FileNotFoundError()


class Operations:
    public = RESOURCES / "tienda/operaciones"
    assets = {"index.html", "operaciones.js", "operaciones.css"}

    def __init__(self, store):
        self.store = store

    def handle(self, method, route, values):
        store = self.store
        if method == "GET" and route == "/resumen":
            with store.transaction() as database:
                return {
                    "eventos": [
                        dict(row) for row in database.execute("SELECT * FROM visitas ORDER BY dia DESC")
                    ],
                    "ordenes": [
                        public_order(row)
                        for row in database.execute(
                            "SELECT * FROM ordenes WHERE (? IS NULL OR id=?) ORDER BY creado DESC LIMIT 100",
                            (values.get("id"), values.get("id")),
                        )
                    ],
                    "pausada": bool(database.execute("SELECT pausada FROM ajustes").fetchone()[0]),
                }
        if method != "POST":
            raise FileNotFoundError()
        if route == "/pausa":
            with store.transaction() as database:
                database.execute("UPDATE ajustes SET pausada=?", (int(values["pausada"] is True),))
            return {"actualizado": True}
        reference = values["id"]
        if route == "/reenviar":
            store.send(reference, resend=True)
        elif route == "/conciliar":
            store.reconcile(reference)
        elif route == "/revocar":
            with store.transaction() as database:
                row = store.lookup(database, reference)
            event, signature = store.provider.simulate(row, "reembolsado")
            store.notify(event, signature)
        else:
            raise FileNotFoundError()
        return {"actualizado": True}
