"""Convenciones de carpetas portables, independientes de Git."""

import re

from .constants import CASES as CASES_DIRECTORY

MAX_RELATIVE_PATH_LENGTH = 100
WINDOWS_MAX_PATH = 260
CASE_PATH_DEPTH = 5  # juzgados/<juzgado>/<persona>/<acta>/<archivo>
DELIVERABLE_EXTENSION = ".md"
# Mantener sincronizados con la tabla de patrones de AGENTS.md y con .agents/rules/organizacion-casos.md.
CASE_LEVEL_PATTERNS = (
    ("<juzgado>", re.compile(r"^(faltas|jait|uacf|pcyf)(-[0-9]+)?-[a-z0-9]+(-[a-z0-9]+)*$")),
    ("<persona>", re.compile(r"^[a-z]+(-[a-z]+)+$")),
    ("<acta>", re.compile(r"^[0-9]+(-[0-9]+)+$")),
)
DELIVERABLE_NAME_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*\.md$")


def case_path_problems(path, root, *, versioned=True):
    """Problemas de patrón de una ruta dentro de juzgados/ (lista vacía si cumple)."""
    parts = path.split("/")
    if len(parts) != CASE_PATH_DEPTH:
        return [
            f"debe tener la forma {CASES_DIRECTORY}/<juzgado>/<persona>/<acta>/<archivo> ({len(parts)} niveles en lugar de {CASE_PATH_DEPTH})"
        ]
    problems = [
        f"{level} '{name}' no cumple {pattern.pattern}"
        for (level, pattern), name in zip(CASE_LEVEL_PATTERNS, parts[1:4])
        if not pattern.match(name) and not (level == "<juzgado>" and name == "por-identificar")
    ]
    file_name = parts[4]
    if file_name.endswith(DELIVERABLE_EXTENSION) and not DELIVERABLE_NAME_PATTERN.match(file_name):
        problems.append(f"el entregable '{file_name}' no cumple {DELIVERABLE_NAME_PATTERN.pattern}")
    if (
        versioned
        and file_name.lower().endswith(".pdf")
        and (root / path).with_suffix(DELIVERABLE_EXTENSION).is_file()
    ):
        problems.append(
            f"'{file_name}' es un PDF generado a partir de un .md: no se versiona (agregarlo a .gitignore; "
            "ver organizacion-casos.md)"
        )
    return problems
