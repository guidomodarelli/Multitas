"""Verifica que todo lo que funciona en Claude Code también esté configurado para Codex (y viceversa).

Controla (ver la sección "Compatibilidad entre Claude Code y Codex" de AGENTS.md):
  1. Skills: cada .agents/skills/<skill>/SKILL.md tiene frontmatter con name igual a la carpeta y una
     description (Codex la usa para elegir la skill), y los stubs de .claude/skills/ están sincronizados.
  2. Hooks: .claude/settings.json y .codex/hooks.json ejecutan los mismos scripts de .agents/hooks/ en los
     mismos eventos y matchers; cada hook .sh de Codex tiene commandWindows; los scripts existen.
  3. Codex: .codex/config.toml habilita features.hooks y no habilita features.default_mode_request_user_input
     (en Codex las preguntas se hacen en texto y el turno termina hasta la respuesta).
  4. Aviso (no error): si el proyecto no figura como trusted en ~/.codex/config.toml, Codex ignora .codex/.

Uso (desde la raíz del proyecto, con cualquier Python 3.10 o superior):
  python .agents/scripts/verificar_paridad.py
Sale con 1 si encuentra diferencias.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SKILLS_DIRECTORY = PROJECT_ROOT / ".agents" / "skills"
HOOKS_DIRECTORY = PROJECT_ROOT / ".agents" / "hooks"
CLAUDE_SETTINGS = PROJECT_ROOT / ".claude" / "settings.json"
CODEX_HOOKS = PROJECT_ROOT / ".codex" / "hooks.json"
CODEX_CONFIG = PROJECT_ROOT / ".codex" / "config.toml"
CODEX_USER_CONFIG = Path.home() / ".codex" / "config.toml"
SYNC_SKILLS_SCRIPT = PROJECT_ROOT / ".agents" / "scripts" / "sincronizar_skills.py"
FRONTMATTER_PATTERN = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
HOOK_SCRIPT_PATTERN = re.compile(r"\.agents/hooks/([\w.-]+\.sh)|ejecutar-hook\.ps1'?\)?\s+([\w.-]+\.sh)")
REQUIRED_CODEX_FEATURES = ("hooks",)
# request_user_input se omite solo después de un timeout: las preguntas obligatorias no pueden depender de ella.
FORBIDDEN_CODEX_FEATURES = ("default_mode_request_user_input",)


def check_skills():
    problems = []
    for skill_directory in sorted(path for path in SKILLS_DIRECTORY.iterdir() if path.is_dir()):
        skill_file = skill_directory / "SKILL.md"
        match = FRONTMATTER_PATTERN.match(skill_file.read_text(encoding="utf-8")) if skill_file.is_file() else None
        if not match:
            problems.append(f"skill {skill_directory.name}: falta SKILL.md con frontmatter")
            continue
        fields = dict(line.split(":", 1) for line in match.group(1).splitlines() if ":" in line)
        if fields.get("name", "").strip() != skill_directory.name:
            problems.append(f"skill {skill_directory.name}: el name del frontmatter debe ser '{skill_directory.name}'")
        if not fields.get("description", "").strip():
            problems.append(f"skill {skill_directory.name}: falta description en el frontmatter (Codex la usa para elegir la skill)")
    sync = subprocess.run([sys.executable, str(SYNC_SKILLS_SCRIPT), "--verificar"], capture_output=True, text=True, encoding="utf-8")
    if sync.returncode != 0:
        problems.append("stubs de .claude/skills/ desincronizados: ejecutar python .agents/scripts/sincronizar_skills.py")
    return problems


def hook_scripts_by_event(config_path, agent_name, problems):
    """{(evento, matcher): {scripts .sh}} de un archivo de hooks; registra problemas de formato."""
    if not config_path.is_file():
        problems.append(f"{agent_name}: falta {config_path.relative_to(PROJECT_ROOT)}")
        return {}
    try:
        hooks = json.loads(config_path.read_text(encoding="utf-8")).get("hooks", {})
    except json.JSONDecodeError as json_error:
        problems.append(f"{agent_name}: {config_path.relative_to(PROJECT_ROOT)} no es JSON válido ({json_error})")
        return {}
    scripts = {}
    for event, groups in hooks.items():
        for group in groups:
            key = (event, group.get("matcher", ""))
            for handler in group.get("hooks", []):
                commands = [handler.get("command", ""), handler.get("commandWindows", "")]
                found = {name for command in commands for match in HOOK_SCRIPT_PATTERN.finditer(command) for name in match.groups() if name}
                if agent_name == "Codex" and ".sh" in handler.get("command", "") and not handler.get("commandWindows"):
                    problems.append(f"Codex: el hook {event} ({key[1]}) ejecuta un .sh sin commandWindows (en Windows Codex no usa bash)")
                scripts.setdefault(key, set()).update(found)
    return scripts


def check_hooks():
    problems = []
    claude_hooks = hook_scripts_by_event(CLAUDE_SETTINGS, "Claude Code", problems)
    codex_hooks = hook_scripts_by_event(CODEX_HOOKS, "Codex", problems)
    for key in sorted(set(claude_hooks) | set(codex_hooks)):
        claude_scripts, codex_scripts = claude_hooks.get(key, set()), codex_hooks.get(key, set())
        if claude_scripts != codex_scripts:
            problems.append(f"hook {key[0]} ({key[1]}): Claude Code ejecuta {sorted(claude_scripts)} y Codex {sorted(codex_scripts)}")
    for script in sorted(set().union(*claude_hooks.values(), *codex_hooks.values())):
        if not (HOOKS_DIRECTORY / script).is_file():
            problems.append(f"hook: no existe .agents/hooks/{script}")
    return problems


def check_codex_config():
    if not CODEX_CONFIG.is_file():
        return [f"Codex: falta {CODEX_CONFIG.relative_to(PROJECT_ROOT)}"]
    text = CODEX_CONFIG.read_text(encoding="utf-8")
    features_section = re.search(r"^\[features\]\s*$(.*?)(?=^\[|\Z)", text, re.MULTILINE | re.DOTALL)
    body = features_section.group(1) if features_section else ""

    def enabled(feature):
        return re.search(rf"^\s*{feature}\s*=\s*true\s*$", body, re.MULTILINE)

    return [
        f"Codex: .codex/config.toml debe tener {feature} = true en [features]"
        for feature in REQUIRED_CODEX_FEATURES if not enabled(feature)
    ] + [
        f"Codex: .codex/config.toml no debe habilitar {feature} (las preguntas se hacen en texto; ver AGENTS.md)"
        for feature in FORBIDDEN_CODEX_FEATURES if enabled(feature)
    ]


def codex_trust_warning():
    if not CODEX_USER_CONFIG.is_file():
        return None
    project_path = str(PROJECT_ROOT).lower()
    for match in re.finditer(r"^\[projects\.['\"](.+?)['\"]\]\s*\ntrust_level\s*=\s*\"trusted\"", CODEX_USER_CONFIG.read_text(encoding="utf-8"), re.MULTILINE):
        if match.group(1).lower().rstrip("\\/") == project_path.rstrip("\\/"):
            return None
    return (
        "Aviso: este proyecto no figura como trusted en ~/.codex/config.toml, así que Codex ignora .codex/ "
        "(hooks y features). Abrir Codex en la raíz del proyecto y aceptar la confianza en la carpeta."
    )


def main():
    problems = check_skills() + check_hooks() + check_codex_config()
    warning = codex_trust_warning()
    if warning:
        print(warning)
    if not problems:
        print("Paridad OK: skills, hooks y configuración de Codex equivalentes a los de Claude Code.")
        return 0
    print("Diferencias entre Claude Code y Codex:")
    for problem in problems:
        print(f"  - {problem}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
