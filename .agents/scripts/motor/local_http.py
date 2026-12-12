"""Servidor efímero de escritorio. El secreto del fragmento no viaja en la URL HTTP."""

import json
import logging
import mimetypes
import secrets
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

from .storage import inside

LOOPBACK = "127.0.0.1"
MAX_PAYLOAD = 256 * 1024
CONTENT_POLICY = (
    "default-src 'self'; object-src 'none'; frame-ancestors 'none'; "
    "base-uri 'none'; form-action 'self'; connect-src 'self'"
)


class LocalServer(ThreadingHTTPServer):
    def __init__(self, application):
        super().__init__((LOOPBACK, 0), Handler)
        self.application = application
        self.token = secrets.token_urlsafe(32)
        self.origin = f"http://{LOOPBACK}:{self.server_port}"
        self.entry = f"{self.origin}/#{self.token}"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        # Las rutas contienen identificadores privados. Solo se registran fallos operativos.
        return

    def respond(self, status, content, mime="application/json", filename=None):
        body = (
            content if isinstance(content, bytes) else json.dumps(content, ensure_ascii=False).encode("utf-8")
        )
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", CONTENT_POLICY)
        self.send_header("X-Content-Type-Options", "nosniff")
        if filename:
            from urllib.parse import quote

            self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + quote(filename))
        self.end_headers()
        self.wfile.write(body)

    def dispatch(self):
        if (
            self.headers.get("Host") != self.server.origin[7:]
            or self.headers.get("Origin", self.server.origin) != self.server.origin
        ):
            return self.respond(403, {"error": "Origen no autorizado."})
        route = urlsplit(self.path)
        app = self.server.application
        name = route.path.lstrip("/") or "index.html"
        if self.command == "GET" and name in app.assets:
            mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
            if name.endswith(".js"):
                mime = "text/javascript"
            return self.respond(200, inside(app.public, name).read_bytes(), mime)
        if not secrets.compare_digest(self.headers.get("X-Sesion", ""), self.server.token):
            return self.respond(403, {"error": "Sesión vencida. Abrí la aplicación nuevamente."})
        values = dict(parse_qsl(route.query, max_num_fields=25))
        if self.command == "POST":
            size = int(self.headers.get("Content-Length", "0"))
            if self.headers.get_content_type() != "application/json" or not 0 < size <= MAX_PAYLOAD:
                return self.respond(400, {"error": "Solicitud inválida o demasiado grande."})
            values = json.loads(self.rfile.read(size))
            if not isinstance(values, dict):
                raise ValueError("Formato de solicitud incorrecto.")
        result = app.handle(self.command, route.path, values)
        if isinstance(result, Download):
            return self.respond(200, result.content, "application/octet-stream", result.name)
        self.respond(200, result)

    def do_GET(self):
        try:
            self.dispatch()
        except FileNotFoundError:
            self.respond(404, {"error": "No se encontró el recurso solicitado."})
        except (KeyError, TypeError, json.JSONDecodeError):
            self.respond(400, {"error": "Comprobá los campos de la solicitud."})
        except (ValueError, RuntimeError) as error:
            self.respond(409, {"error": str(error)[:300]})
        except OSError as error:
            logging.warning("Operación local %s fallida, código %s", self.command, error.errno)
            self.respond(503, {"error": "Comprobá el espacio, los permisos y la conexión de la unidad."})
        except Exception as error:
            logging.error("Operación local %s fallida, tipo %s", self.command, type(error).__name__)
            self.respond(500, {"error": "No se completó la operación. Consultá el diagnóstico local."})

    do_POST = do_GET


class Download:
    def __init__(self, name, content):
        self.name = name
        self.content = content


def run(application):
    with LocalServer(application) as server:
        webbrowser.open(server.entry)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            return
