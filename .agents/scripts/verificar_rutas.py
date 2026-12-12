"""Verifica que las rutas del repositorio funcionen en Windows sin configuración extra y respeten los patrones de los casos.

Controla dos cosas (ver la sección "Rutas y nombres de los casos" de AGENTS.md):
  1. Largo: ninguna ruta relativa supera 100 caracteres. Windows limita las rutas a 260 caracteres
     (MAX_PATH) contando la carpeta del clon, así que con ese máximo el repositorio se puede clonar en
     cualquier carpeta de hasta 158 caracteres sin activar core.longpaths.
  2. Patrones de juzgados/<juzgado>/<persona>/<acta>/<archivo>: nombres de carpeta y de entregables .md.
     Los documentos de entrada (actas, notificaciones) conservan su nombre original y solo se controla su largo.

Uso (desde la raíz del proyecto, con cualquier Python 3.10 o superior):
  python .agents/scripts/verificar_rutas.py

Revisa los archivos versionados y los nuevos aún no agregados (respetando .gitignore). Sale con 1 si
alguna ruta no cumple, e indica cuál y por qué.
"""
import argparse
import subprocess
import sys
from pathlib import Path

from motor.storage import workspace, inside
from motor.paths import (MAX_RELATIVE_PATH_LENGTH, WINDOWS_MAX_PATH, CASES_DIRECTORY,
                         case_path_problems as validate_case_path)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
GIT_LIST_COMMANDS = (
    ["git", "ls-files", "-z"],
    ["git", "ls-files", "-z", "--others", "--exclude-standard"],
)


def repository_paths():
    """Rutas relativas de los archivos versionados y de los nuevos no ignorados que existen en disco.

    Se descartan las entradas del índice cuyo archivo ya no existe (renombrados o borrados sin
    agregar al staging): el largo y los patrones se controlan sobre lo que efectivamente se va a versionar.
    """
    paths = set()
    for command in GIT_LIST_COMMANDS:
        try:
            result = subprocess.run(command, cwd=PROJECT_ROOT, capture_output=True, check=True)
        except (OSError, subprocess.CalledProcessError) as git_error:
            raise SystemExit(f"verificar_rutas.py: no se pudo ejecutar '{' '.join(command)}' en {PROJECT_ROOT}: {git_error}") from git_error
        paths.update(path for path in result.stdout.decode("utf-8").split("\0") if path)
    return sorted(path for path in paths if (PROJECT_ROOT / path).is_file())


def case_path_problems(path):
    return validate_case_path(path, PROJECT_ROOT)


def validate_data(space):
    problems = []
    for path in space.cases.rglob("*"):
        name = path.relative_to(space.root).as_posix()
        checked = inside(space.root, name)
        if checked.is_file():
            if len(name) > MAX_RELATIVE_PATH_LENGTH:
                problems.append("Acortar la ruta del documento privado.")
            problems.extend(validate_case_path(name, space.root, versioned=False))
    return problems


def main():
    parser = argparse.ArgumentParser(description="Verificar rutas del clon o de los datos privados.")
    parser.add_argument("--datos", action="store_true")
    options = parser.parse_args()
    if options.datos or (PROJECT_ROOT / "instalacion.json").is_file():
        issues = validate_data(workspace())
        if issues:
            print(f"Hay {len(issues)} problemas en las rutas privadas. Revisá nombres y longitudes.")
            return 1
        print("Rutas privadas verificadas.")
        return 0
    problems_by_path = {}
    for path in repository_paths():
        problems = []
        if len(path) > MAX_RELATIVE_PATH_LENGTH:
            problems.append(f"{len(path)} caracteres (+{len(path) - MAX_RELATIVE_PATH_LENGTH} sobre el máximo de {MAX_RELATIVE_PATH_LENGTH})")
        if path.startswith(f"{CASES_DIRECTORY}/"):
            problems.extend(case_path_problems(path))
        if problems:
            problems_by_path[path] = problems

    if not problems_by_path:
        print(
            f"Rutas OK: ninguna supera {MAX_RELATIVE_PATH_LENGTH} caracteres (clonable en carpetas de hasta "
            f"{WINDOWS_MAX_PATH - MAX_RELATIVE_PATH_LENGTH - 2} caracteres) y los casos cumplen los patrones."
        )
        return 0
    print('Rutas que no cumplen (ver "Rutas y nombres de los casos" en AGENTS.md):')
    for path, problems in problems_by_path.items():
        print(f"  {path}")
        for problem in problems:
            print(f"    - {problem}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
