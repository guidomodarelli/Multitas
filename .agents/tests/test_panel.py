"""Recorrido real por HTTP sobre un expediente sintético."""

import json
import tempfile
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from soporte import require_modules

require_modules("lxml", "pymupdf", "markdown")
from threading import Thread

from expediente import create_case
from motor.local_http import LocalServer
from motor.panel import Panel
from motor.storage import Workspace


class PanelTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.path, self.data = create_case(self.root)
        self.server = LocalServer(Panel(Workspace(self.root)))
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        Thread(target=self.server.serve_forever, daemon=True).start()

    def call(self, route, data=None, origin=None, authorized=True):
        headers = {"Origin": origin or self.server.origin, "Content-Type": "application/json"}
        if authorized:
            headers["X-Sesion"] = self.server.token
        payload = json.dumps(data).encode() if data is not None else None
        request = urllib.request.Request(self.server.origin + route, headers=headers, data=payload)
        with urllib.request.urlopen(request, timeout=5) as response:
            return json.load(response)

    def test_session_and_filters(self):
        for options in (dict(origin="https://tercero.invalid"), dict(authorized=False)):
            with self.assertRaises(urllib.error.HTTPError) as raised:
                self.call("/casos", **options)
            self.assertEqual(raised.exception.code, 403)
            raised.exception.close()
        self.assertEqual(self.call("/casos?buscar=ejemplo")["total"], 1)
        self.assertEqual(self.call("/estadisticas?buscar=ejemplo")["total"], 1)
        self.assertEqual(self.call("/casos?cargo=velocidad")["total"], 0)
        [case] = self.call("/casos")["casos"]
        url = "/casos/" + case["id"]
        info = self.call(url)
        self.assertEqual(info["problemas"], [])
        with self.assertRaises(urllib.error.HTTPError) as denied:
            self.call(url + "/archivo?nombre=../archivo.txt")
        denied.exception.close()
        self.path.write_text("Nueva versión", encoding="utf-8")
        with self.assertRaises(urllib.error.HTTPError) as raised:
            self.call(url + "/exportaciones", dict(formato="pdf", version=info["version"]))
        self.assertEqual(raised.exception.code, 409)
        raised.exception.close()
