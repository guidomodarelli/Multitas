"""Comprobar con el intérprete distribuido una cuenta de ensayo recién creada."""

import os
import subprocess
import sys
from pathlib import Path

from escritorio import Desktop, install_directory
from motor.release import Installation, verify_installed
from motor.storage import digest


def verify_profile(root, action, account, other):
    """Probar instalación por usuario y lectura propia después de reinstalar."""
    if os.name != "nt" or Path.home().name.lower() != account.lower():
        raise RuntimeError("La prueba necesita el perfil descartable indicado.")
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
        Path("resultado-" + sys.argv[3] + ".txt").write_text(
            f"{frame.name}, línea {frame.lineno}. {detail}", encoding="utf-8"
        )
        raise
