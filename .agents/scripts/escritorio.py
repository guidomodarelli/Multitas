"""Entrada del intérprete incluido, tanto en instalación temporal como en versión activa."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from threading import Thread
import webbrowser

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motor.constants import PROGRAM
from motor.local_http import LocalServer, Download
from motor.release import Installation, DESCRIPTOR, PLATFORM, RUNTIME_PATH, ENTRY_POINT
from motor.storage import Workspace, atomic_write, read_json, inside
from motor.territories import catalog


def smoke():
    from motor import batches, backups, exports, word, panel
    from motor.review import current_approval

    if not catalog() or not all((batches, backups, exports, word, panel, current_approval)):
        raise RuntimeError("Faltan componentes.")
    with tempfile.TemporaryDirectory() as root:
        space = Workspace(Path(root).resolve())
        space.cases.mkdir()
        report = panel.Panel(space).handle("GET", "/casos", {})
        if report["total"]:
            raise RuntimeError("Se esperaba una instalación vacía.")


def install_directory():
    root = Path(os.environ["LOCALAPPDATA"]) if os.name == "nt" else Path.home() / ".local/share"
    return root / "Margen"


def shortcut(program):
    if os.name == "nt":
        executable = program / "runtime/pythonw.exe"
        command = """$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut((Join-Path $shell.SpecialFolders('Desktop') 'Margen.lnk'))
$link.TargetPath = $env:MARGEN_PY
$link.Arguments = '-I -B "' + $env:MARGEN_APP + '"'
$link.WorkingDirectory = $env:MARGEN_DIR
$link.Save()"""
        subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
            check=True,
            env=dict(
                os.environ,
                MARGEN_PY=str(executable),
                MARGEN_APP=str(program / ENTRY_POINT),
                MARGEN_DIR=str(program),
            ),
            creationflags=subprocess.CREATE_NO_WINDOW,
            timeout=20,
        )
    else:
        desktop = Path.home() / ".local/share/applications/margen.desktop"
        executable = program / RUNTIME_PATH[PLATFORM]
        atomic_write(
            desktop,
            f'[Desktop Entry]\nName=Margen\nType=Application\nTerminal=false\nExec="{executable}" -I -B "{program / ENTRY_POINT}"\n',
        )
        desktop.chmod(0o700)


def launch_panel(space):
    from motor.panel import Panel

    server = LocalServer(Panel(space))
    Thread(target=server.serve_forever, daemon=True).start()
    webbrowser.open(server.entry)
    return server


def example(space):
    import pymupdf
    from motor.batches import inventory

    folder = space.inbox
    folder.mkdir(exist_ok=True)
    path = inside(folder, "ejemplo.pdf")
    if not path.exists():
        with pymupdf.open() as document:
            page = document.new_page()
            page.insert_text(
                (50, 80),
                "DEMOSTRACIÓN - SIN VALIDEZ\nACTA DE INFRACCION 00-000-00000001-0\n"
                "Titular: Ana Ejemplo\nDominio: ZZ000ZZ\nFecha del hecho: 01/10/2026\n"
                "Juzgado Demo\nDocumento ficticio para aprender el flujo.",
                fontsize=15,
            )
            with path.open("xb") as stream:
                stream.write(document.tobytes())
    result = inventory(space, "ejemplo", [path])
    return {"paginas": len(result["documentos"][0]["paginas"]), "actas": result["actas"]}


class Desktop:
    public = PROGRAM / ".agents/escritorio"
    assets = {"index.html", "app.js", "app.css"}

    def __init__(self, installation, package):
        self.installation = installation
        self.package = package
        self.panels = []
        self.server = None

    def handle(self, method, route, values):
        install = self.installation
        if method == "GET" and route == "/estado":
            info = read_json(PROGRAM / DESCRIPTOR)
            return {
                **install.diagnostics(),
                "candidata": info["version"],
                "instalador": bool(self.package),
                "programa": str(install.active or ""),
                "datos": str(install.space.root),
                "agentes": [agent for agent in ("claude", "codex") if shutil.which(agent)],
                "modulos": {item["nombre"]: item["estado"] for item in catalog().values()},
                "novedades": (PROGRAM / ".agents/novedades.md").read_text(encoding="utf-8").split("\n# ")[0],
            }
        if method == "GET" and route == "/diagnostico":
            return Download("diagnostico.json", json.dumps(install.diagnostics()).encode())
        if method != "POST":
            raise FileNotFoundError()
        if route == "/salir":
            for panel in self.panels:
                panel.shutdown()
                panel.server_close()
            Thread(target=self.server.shutdown, daemon=True).start()
            return {"mensaje": "Aplicación cerrada. Podés cerrar esta página."}
        if route == "/consultar":
            return install.consult(values["url"])
        if route == "/desinstalar" and self.package and values.get("confirmar") is True:
            install.uninstall()
            if os.name == "nt":
                subprocess.run(
                    [
                        "powershell.exe",
                        "-NoProfile",
                        "-NonInteractive",
                        "-Command",
                        "$dir=(New-Object -ComObject WScript.Shell).SpecialFolders('Desktop'); "
                        "Remove-Item -LiteralPath (Join-Path $dir 'Margen.lnk') -ErrorAction SilentlyContinue",
                    ],
                    check=True,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
            else:
                (Path.home() / ".local/share/applications/margen.desktop").unlink(missing_ok=True)
            return {"mensaje": "Aplicación retirada. Los expedientes y las copias se conservaron."}
        if route == "/recuperar":
            install.use_restored(Path(values["datos"]))
            return {"mensaje": "Datos recuperados. Volvé a abrir el panel para verlos."}
        if route in ("/instalar", "/volver", "/actualizar"):
            if route == "/actualizar":
                install.update(values["url"], values["boletin"])
            elif route == "/volver":
                install.rollback(values.get("confirmar") is True)
            else:
                package = self.package if not values.get("ruta") else Path(values["ruta"])
                if not package or not package.is_file():
                    raise ValueError("Elegí el archivo de actualización firmado.")
                install.install(package)
            try:
                shortcut(install.active)
            except (OSError, subprocess.SubprocessError):
                return {
                    "mensaje": "Versión activa. No se pudo crear el acceso. Volvé a abrir el instalador para reintentar."
                }
            return {"mensaje": "Versión comprobada. Ya podés abrir el archivo local."}
        if not install.active:
            raise ValueError("Primero completá la instalación.")
        if route == "/panel":
            self.panels.append(launch_panel(install.space))
            return {"mensaje": "Panel abierto en el navegador de este equipo."}
        if route == "/ejemplo":
            return example(install.space)
        if route == "/abrir":
            target = install.space.root if values.get("datos") else install.active
            if os.name == "nt":
                os.startfile(target)
            else:
                subprocess.Popen(["xdg-open", str(target)])
            return {"mensaje": "Carpeta abierta."}
        raise FileNotFoundError()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--paquete", type=Path)
    parser.add_argument("--comprobar", action="store_true")
    parser.add_argument("--ensayo", action="store_true")
    options = parser.parse_args()
    if options.comprobar:
        smoke()
        print("MARGEN_OK")
        return
    info = read_json(PROGRAM / DESCRIPTOR)
    if options.ensayo:
        with tempfile.TemporaryDirectory() as directory:
            installation = Installation(Path(directory), info["clave_publica"])
            installation.install(options.paquete)
            result = example(installation.space)
            if result != {"paginas": 1, "actas": 1}:
                raise RuntimeError("El ejemplo no se pudo leer.")
            print(json.dumps({"resultado": "ok", **installation.diagnostics(), **result}))
        return
    installation = Installation(
        install_directory() if options.paquete else PROGRAM.parent.parent, info["clave_publica"]
    )
    application = Desktop(installation, options.paquete)
    with LocalServer(application) as server:
        application.server = server
        webbrowser.open(server.entry)
        server.serve_forever()


if __name__ == "__main__":
    main()
