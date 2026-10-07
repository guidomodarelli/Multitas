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
import re
import subprocess
import sys
from pathlib import Path

MAX_RELATIVE_PATH_LENGTH = 100
WINDOWS_MAX_PATH = 260
PROJECT_ROOT = Path(__file__).resolve().parents[2]
CASES_DIRECTORY = "juzgados"
CASE_PATH_DEPTH = 5  # juzgados/<juzgado>/<persona>/<acta>/<archivo>
DELIVERABLE_EXTENSION = ".md"
# Mantener sincronizados con la tabla de patrones de AGENTS.md y con .agents/rules/organizacion-casos.md.
CASE_LEVEL_PATTERNS = (
    ("<juzgado>", re.compile(r"^(faltas|jait)(-[0-9]+)?-[a-z0-9]+(-[a-z0-9]+)*$")),
    ("<persona>", re.compile(r"^[a-z]+(-[a-z]+)+$")),
    ("<acta>", re.compile(r"^[0-9]+(-[0-9]+)+$")),
)
DELIVERABLE_NAME_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*\.md$")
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
    """Problemas de patrón de una ruta dentro de juzgados/ (lista vacía si cumple)."""
    parts = path.split("/")
    if len(parts) != CASE_PATH_DEPTH:
        return [f"debe tener la forma {CASES_DIRECTORY}/<juzgado>/<persona>/<acta>/<archivo> ({len(parts)} niveles en lugar de {CASE_PATH_DEPTH})"]
    problems = [
        f"{level} '{name}' no cumple {pattern.pattern}"
        for (level, pattern), name in zip(CASE_LEVEL_PATTERNS, parts[1:4])
        if not pattern.match(name) and not (level == "<juzgado>" and name == "por-identificar")
    ]
    file_name = parts[4]
    if file_name.endswith(DELIVERABLE_EXTENSION) and not DELIVERABLE_NAME_PATTERN.match(file_name):
        problems.append(f"el entregable '{file_name}' no cumple {DELIVERABLE_NAME_PATTERN.pattern}")
    if file_name.lower().endswith(".pdf") and (PROJECT_ROOT / path).with_suffix(DELIVERABLE_EXTENSION).is_file():
        problems.append(
            f"'{file_name}' es un PDF generado a partir de un .md: no se versiona (agregarlo a .gitignore; "
            "ver organizacion-casos.md)"
        )
    return problems


def main():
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
