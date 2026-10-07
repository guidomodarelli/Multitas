"""Genera en .claude/skills/ los SKILL.md de descubrimiento de las skills que viven en .agents/skills/.

Claude Code solo descubre skills de proyecto en .claude/skills/. Como los symlinks no son portables
(en Windows requieren permisos de administrador o modo desarrollador), cada skill tiene en
.claude/skills/<skill>/SKILL.md una copia de su frontmatter que redirige al SKILL.md real.

Uso (desde la raíz del proyecto, con cualquier Python 3.10 o superior):
  python .agents/scripts/sincronizar_skills.py            # crea, actualiza y elimina stubs
  python .agents/scripts/sincronizar_skills.py --verificar # solo informa diferencias; sale con 1 si las hay

Ejecutarlo cada vez que se crea, renombra o elimina una skill, o cambia su nombre o su descripción.
"""
import argparse
import re
import shutil
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_SKILLS_DIRECTORY = PROJECT_ROOT / ".agents" / "skills"
DISCOVERY_SKILLS_DIRECTORY = PROJECT_ROOT / ".claude" / "skills"
SKILL_FILE_NAME = "SKILL.md"
FRONTMATTER_PATTERN = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
STUB_MARKER = "Archivo de descubrimiento para Claude Code"


def build_stub(skill_name, frontmatter):
    """Arma el SKILL.md de descubrimiento con el mismo frontmatter que la skill real."""
    return (
        f"---\n{frontmatter}\n---\n\n"
        f"<!-- {STUB_MARKER}. No editar a mano: lo genera .agents/scripts/sincronizar_skills.py "
        f"a partir de .agents/skills/{skill_name}/SKILL.md. -->\n\n"
        f"Leer y seguir `.agents/skills/{skill_name}/SKILL.md`. Sus comandos se ejecutan desde la raíz del proyecto.\n"
    )


def expected_stubs():
    """Devuelve {nombre de skill: contenido esperado del stub} para cada skill de .agents/skills/."""
    stubs = {}
    for skill_directory in sorted(path for path in SOURCE_SKILLS_DIRECTORY.iterdir() if path.is_dir()):
        skill_file = skill_directory / SKILL_FILE_NAME
        if not skill_file.is_file():
            raise SystemExit(f"sincronizar_skills.py: falta {skill_file.relative_to(PROJECT_ROOT)}.")
        frontmatter_match = FRONTMATTER_PATTERN.match(skill_file.read_text(encoding="utf-8"))
        if not frontmatter_match:
            raise SystemExit(f"sincronizar_skills.py: {skill_file.relative_to(PROJECT_ROOT)} no empieza con un frontmatter '---'.")
        stubs[skill_directory.name] = build_stub(skill_directory.name, frontmatter_match.group(1))
    return stubs


def orphan_stub_directories(skill_names):
    """Stubs generados por este script cuya skill ya no existe en .agents/skills/."""
    if not DISCOVERY_SKILLS_DIRECTORY.is_dir():
        return []
    orphans = []
    for directory in DISCOVERY_SKILLS_DIRECTORY.iterdir():
        stub_file = directory / SKILL_FILE_NAME
        if directory.name not in skill_names and stub_file.is_file() and STUB_MARKER in stub_file.read_text(encoding="utf-8"):
            orphans.append(directory)
    return orphans


def main(command_line=None):
    parser = argparse.ArgumentParser(description="Sincroniza los stubs de .claude/skills/ con .agents/skills/.")
    parser.add_argument("--verificar", action="store_true", help="Solo informa diferencias, sin escribir.")
    arguments = parser.parse_args(command_line)

    stubs = expected_stubs()
    differences = []
    for skill_name, content in stubs.items():
        stub_file = DISCOVERY_SKILLS_DIRECTORY / skill_name / SKILL_FILE_NAME
        current = stub_file.read_text(encoding="utf-8") if stub_file.is_file() else None
        if current != content:
            differences.append(f"{'actualizar' if current else 'crear'} {stub_file.relative_to(PROJECT_ROOT)}")
            if not arguments.verificar:
                stub_file.parent.mkdir(parents=True, exist_ok=True)
                stub_file.write_text(content, encoding="utf-8")
    for orphan in orphan_stub_directories(stubs.keys()):
        differences.append(f"eliminar {orphan.relative_to(PROJECT_ROOT)}")
        if not arguments.verificar:
            shutil.rmtree(orphan)

    if not differences:
        print(f"Stubs sincronizados: {len(stubs)} skills.")
        return 0
    print(("Diferencias:\n  " if arguments.verificar else "Cambios aplicados:\n  ") + "\n  ".join(differences))
    return 1 if arguments.verificar else 0


if __name__ == "__main__":
    sys.exit(main())
