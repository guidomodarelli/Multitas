"""Entrada del intérprete incluido, tanto en instalación temporal como en versión activa."""

import argparse
import json
import os
import plistlib
import shlex
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from threading import Lock, Thread
import webbrowser

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motor.constants import PROGRAM
from motor.local_http import LocalServer, Download
from motor.locking import exclusive
from motor.release import (
    DESCRIPTOR,
    ENTRY_POINT,
    INSTALL_LOCK,
    PLATFORM,
    RUNTIME_PATH,
    Installation,
    InstallAttempt,
    protect_upgrade,
    verify_installed,
)
from motor.storage import Workspace, atomic_write, read_json, inside
from motor.territories import catalog


def smoke():
    from motor import batches, backups, exports, word, queries
    from motor.review import current_approval

    if not catalog() or not all((batches, backups, exports, word, queries, current_approval)):
        raise RuntimeError("Faltan componentes.")
    with tempfile.TemporaryDirectory() as root:
        space = Workspace(Path(root).resolve())
        space.cases.mkdir()
        report = queries.list_cases(space, {})
        if report["total"]:
            raise RuntimeError("Se esperaba una instalación vacía.")


def install_directory():
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support/Margen"
    root = Path(os.environ["LOCALAPPDATA"]) if os.name == "nt" else Path.home() / ".local/share"
    return root / "Margen"


def identify_copy(location):
    """Distinguir los recursos de instalación en la ruta elegida, sin explorar el archivo privado."""
    if not location.is_absolute() or location.is_symlink() or not location.is_dir():
        raise ValueError("Indicá la carpeta del programa anterior en este equipo.")
    if inside(location, ".agents/skills/analizar-acta/SKILL.md").is_file():
        if inside(location, DESCRIPTOR).is_file() and inside(location, ENTRY_POINT).is_file():
            kind = "version"
        elif inside(location, ".git").exists():
            kind = "clon"
        else:
            raise ValueError("No se identificó el tipo de instalación.")
    else:
        raise ValueError("No se detectó el programa. Elegí su carpeta y no una carpeta de expedientes.")
    label = "un clon de desarrollo" if kind == "clon" else "una versión instalada"
    return {
        "tipo": kind,
        "mensaje": f"Se reconoció {label}. Podés conservarla y trabajar por separado. "
        "Si querés importar los expedientes, generá un respaldo cifrado en la copia anterior y "
        "usá Recuperar datos en la instalación nueva. No se movió ningún documento.",
    }


MAC_EXECUTABLE = "MacOS/Margen"
MAC_INFO = "Info.plist"


def mac_shortcut(root, program):
    """Crear el acceso de Finder junto a la instalación o retirar solo sus dos archivos propios."""
    contents = inside(root, "Margen.app/Contents")
    shortcut_path = inside(contents, MAC_EXECUTABLE)
    info = inside(contents, MAC_INFO)
    if program is None:
        shortcut_path.unlink(missing_ok=True)
        info.unlink(missing_ok=True)
        return
    executable = program / RUNTIME_PATH[PLATFORM]
    command = shlex.join([str(executable), "-I", "-B", str(program / ENTRY_POINT)])
    atomic_write(shortcut_path, "#!/bin/sh\nexec " + command + "\n")
    shortcut_path.chmod(0o700)
    atomic_write(info, plistlib.dumps({
        "CFBundleExecutable": shortcut_path.name,
        "CFBundleIdentifier": "ar.margen.ensayo",
        "CFBundleName": "Margen",
        "CFBundlePackageType": "APPL",
    }))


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
    elif sys.platform == "darwin":
        mac_shortcut(install_directory(), program)
    else:
        desktop = Path.home() / ".local/share/applications/margen.desktop"
        executable = program / RUNTIME_PATH[PLATFORM]
        atomic_write(
            desktop,
            f'[Desktop Entry]\nName=Margen\nType=Application\nTerminal=false\nExec="{executable}" -I -B "{program / ENTRY_POINT}"\n',
        )
        desktop.chmod(0o700)


def open_active(install):
    """Reabrir con el intérprete y el programa firmados de la versión activa."""
    with exclusive(install.root / INSTALL_LOCK):
        program = install.active
        if not program:
            raise ValueError("Primero completá la instalación.")
        verify_installed(program, install.key)
        process = subprocess.Popen(
            [str(program / RUNTIME_PATH[PLATFORM]), "-I", "-B", str(program / ENTRY_POINT)],
            cwd=program,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        Thread(target=process.wait, daemon=True).start()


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
        self.server = None
        self.operation = Lock()
        self.attempt = None

    def status(self):
        install = self.installation
        active = install.active
        resources = (active or PROGRAM) / ".agents"
        location, available = install.data_status()
        return {
            **install.diagnostics(),
            "candidata": read_json(PROGRAM / DESCRIPTOR)["version"],
            "instalador": bool(self.package),
            "programa": str(active or ""),
            "requiere_reapertura": bool(active and active != PROGRAM),
            "datos": str(location),
            "datos_disponibles": available,
            "agentes": [agent for agent in ("claude", "codex") if shutil.which(agent)],
            "modulos": {item["nombre"]: item["estado"] for item in catalog(resources).values()},
            "novedades": (resources / "novedades.md").read_text(encoding="utf-8").split("\n# ")[0],
        }

    def handle(self, method, route, values):
        install = self.installation
        if method == "GET" and route == "/estado":
            return self.status()
        if method == "GET" and route == "/diagnostico":
            return Download("diagnostico.json", json.dumps(install.diagnostics()).encode())
        if method != "POST":
            raise FileNotFoundError()
        if route == "/cancelar":
            current = self.attempt
            if not current or not current.cancel():
                raise ValueError("No hay una instalación que pueda cancelarse.")
            return {"mensaje": "Cancelación solicitada. Esperá la confirmación."}
        if route == "/otra-copia":
            return identify_copy(Path(values["carpeta"]))
        if route == "/salir":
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
            elif sys.platform == "darwin":
                mac_shortcut(install_directory(), None)
            else:
                (Path.home() / ".local/share/applications/margen.desktop").unlink(missing_ok=True)
            return {"mensaje": "Aplicación retirada. Los expedientes y las copias se conservaron."}
        if route == "/restaurar":
            install.restore_backup(Path(values["archivo"]), Path(values["destino"]), values["clave"])
            return {
                "mensaje": "Copia verificada. Revisá los archivos y confirmá la carpeta para empezar a usarla."
            }
        if route == "/recuperar":
            install.use_restored(Path(values["datos"]))
            return {"mensaje": "Datos recuperados. Continuá en Claude Code o Codex."}
        if route in ("/instalar", "/volver", "/actualizar"):
            if not self.operation.acquire(blocking=False):
                raise ValueError("Ya hay una instalación en curso.")
            try:
                if route == "/volver":
                    install.rollback(values.get("confirmar") is True)
                else:
                    self.attempt = InstallAttempt()
                    if route == "/actualizar":
                        install.update(values["url"], values["boletin"], attempt=self.attempt)
                    else:
                        package = self.package if not values.get("ruta") else Path(values["ruta"])
                        if not package or not package.is_file():
                            raise ValueError("Elegí el archivo de actualización firmado.")
                        install.install(package, attempt=self.attempt)
            finally:
                self.attempt = None
                self.operation.release()
            try:
                shortcut(install.active)
            except (OSError, subprocess.SubprocessError):
                return {"mensaje": "Versión activa. Falló el acceso directo. Usá «Abrir versión activa»."}
            return {"mensaje": "Versión comprobada. Abrí la versión activa para continuar."}
        if not install.active:
            raise ValueError("Primero completá la instalación.")
        if route == "/reabrir":
            open_active(install)
            return {"mensaje": "La versión activa se abre en otra ventana. Podés cerrar este asistente."}
        if route == "/ejemplo" and install.active != PROGRAM:
            raise ValueError("Abrí la versión activa para trabajar con sus reglas y recursos.")
        if route == "/ejemplo":
            return example(install.space)
        if route == "/abrir":
            target = install.space.root if values.get("datos") else install.active
            if os.name == "nt":
                os.startfile(target)
            else:
                subprocess.Popen(["/usr/bin/open" if sys.platform == "darwin" else "xdg-open", str(target)])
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
        protect_upgrade(PROGRAM)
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
