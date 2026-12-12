"""Comprobar con el intérprete distribuido una cuenta de ensayo recién creada."""

import csv
import os
import subprocess
import sys
from pathlib import Path

from escritorio import Desktop, install_directory
from motor.release import Installation, verify_installed
from motor.storage import digest


PROFILE_LIST = r"SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList"
USER_FOLDERS = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"


def verify_profile(root, action, account, other):
    """Comprobar el SID en ejecución y usar las carpetas del perfil registrado por Windows."""
    import winreg

    identity = subprocess.check_output(["whoami.exe", "/user", "/fo", "csv", "/nh"], text=True)
    [name, sid] = next(csv.reader(identity.splitlines()))
    if name.split("\\")[-1].lower() != account.lower():
        raise RuntimeError("La identidad en ejecución no es la cuenta de prueba.")
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, PROFILE_LIST + "\\" + sid) as profile:
        home = Path(os.path.expandvars(winreg.QueryValueEx(profile, "ProfileImagePath")[0]))
    if not home.is_dir() or home.name.lower() != account.lower():
        raise RuntimeError("La cuenta no tiene un perfil de prueba independiente.")
    os.environ["USERPROFILE"] = str(home)
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, USER_FOLDERS) as folders:
        local = Path(os.path.expandvars(winreg.QueryValueEx(folders, "Local AppData")[0]))
    if not local.is_relative_to(home):
        raise RuntimeError("El almacenamiento local no pertenece a la identidad actual.")
    temporary = local / "Temp"
    temporary.mkdir(parents=True, exist_ok=True)
    os.environ.update(USERPROFILE=str(home), LOCALAPPDATA=str(local), TEMP=str(temporary), TMP=str(temporary))
    package = root / "Margen-1.7.9-windows-x64.margen"
    key = (root / "publica.txt").read_text(encoding="ascii").strip()
    app = Installation(install_directory(), key)
    if not app.root.is_relative_to(Path.home().resolve()):
        raise RuntimeError("La ubicación no pertenece al perfil de ensayo.")
    original = app.space.inbox / "ejemplo.pdf"
    if action == "instalar":
        if app.root.exists():
            raise RuntimeError("El perfil debe empezar sin instalación.")
        desktop = Desktop(app, package)
        desktop.handle("POST", "/instalar", {})
        if any(app.space.cases.iterdir()):
            raise RuntimeError("La instalación debe empezar sin casos.")
        # El ejecutor está en la copia de ensayo. Abrir el programa efectivamente instalado.
        result = subprocess.run(
            [str(app.active / "runtime/python.exe"), "-I", "-B", "-c",
             "from escritorio import example, install_directory; from motor.release import Installation; "
             "import sys; print(example(Installation(install_directory(), sys.argv[1]).space)['actas'])", key],
            cwd=app.active, capture_output=True, text=True, check=True, timeout=60,
        )
        if result.stdout.strip() != "1" or not original.is_file():
            raise RuntimeError("El programa instalado no pudo leer el ejemplo.")
        (app.root / "huella.txt").write_text(digest(original), encoding="ascii")
        desktop.handle("POST", "/instalar", {})
    elif action == "comprobar":
        foreign = Path.home().parent / other / original.relative_to(Path.home())
        try:
            with foreign.open("rb"):
                raise RuntimeError("La cuenta pudo leer el ejemplo ajeno.")
        except PermissionError:
            pass
    else:
        raise ValueError("Etapa de prueba desconocida.")
    verify_installed(app.active, key)
    if digest(original) != (app.root / "huella.txt").read_text(encoding="ascii"):
        raise RuntimeError("El ejemplo propio cambió durante la reinstalación.")


if __name__ == "__main__":
    try:
        verify_profile(Path(__file__).resolve().parent, *sys.argv[1:])
    except Exception as error:
        import traceback

        # La consola del segundo perfil no está conectada al registro del trabajo.
        frame = traceback.extract_tb(error.__traceback__)[-1]
        detail = str(error) if type(error) is RuntimeError else type(error).__name__
        print(f"ENSAYO: {frame.name}, línea {frame.lineno}. {detail}", file=sys.stderr)
        sys.exit(1)
