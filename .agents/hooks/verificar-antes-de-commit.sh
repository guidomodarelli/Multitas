#!/usr/bin/env bash
# Hook PreToolUse compartido por Claude Code (.claude/settings.json) y Codex (.codex/hooks.json), matcher "Bash":
# antes de un "git commit" ejecuta las verificaciones del proyecto y bloquea el commit si alguna falla.
# En Windows, Codex lo ejecuta a través de .agents/hooks/ejecutar-hook.ps1.
#
# Verificaciones: rutas, paridad Claude Code/Codex, escritos y tests de los scripts.
# Bloquea con {"hookSpecificOutput":{"permissionDecision":"deny",...}}, formato que aceptan los dos agentes.
# Si no hay Python, no bloquea: avisa que las verificaciones no se ejecutaron (ver .agents/rules/entorno.md).
# Solo depende de git y bash para decidir; las verificaciones son scripts de Python de la biblioteca estándar.

# shellcheck source=comun.sh
source "$(dirname "${BASH_SOURCE[0]}")/comun.sh"

# Comando "git commit" en cualquier forma: "git commit", "git -c x=y commit", "cd ... && git commit".
GIT_COMMIT_PATTERN='git([[:space:]]+-[^[:space:]]+([[:space:]]+[^-[:space:]][^[:space:]]*)?)*[[:space:]]+commit([^-[:alnum:]]|$)'
MAX_REASON_LINES=40

hook_input="$(cat)"
# El comando llega en tool_input.command del JSON; alcanza con buscar el patrón en la entrada completa.
printf '%s' "$hook_input" | grep -Eq "$GIT_COMMIT_PATTERN" || exit 0
cd_repository_root || exit 0

python_command=""
for candidate in .venv/Scripts/python.exe .venv/bin/python python3 python py; do
  if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >/dev/null 2>&1; then
    python_command="$candidate"
    break
  fi
done
if [ -z "$python_command" ]; then
  message="$(json_escape "Verificaciones previas al commit no ejecutadas: no se encontró Python 3.10 o superior. Preparar el entorno (.agents/rules/entorno.md) y correrlas a mano.")"
  printf '{"systemMessage":"%s"}\n' "$message"
  exit 0
fi

failures=""
run_check() {
  local name="$1"
  shift
  local output
  if ! output="$(PYTHONIOENCODING=utf-8 "$python_command" "$@" 2>&1)"; then
    # Saltos de línea reales: nunca printf %b, que interpretaría las barras de las rutas de Windows (\f, \b...).
    failures+="== ${name} =="$'\n'"$(printf '%s' "$output" | tail -n "$MAX_REASON_LINES")"$'\n'
  fi
}

run_check "verificar_rutas.py" .agents/scripts/verificar_rutas.py
run_check "verificar_paridad.py" .agents/scripts/verificar_paridad.py
run_check "verificar_escritos.py" .agents/scripts/verificar_escritos.py
if [ -d .agents/tests ]; then
  run_check "tests (.agents/tests)" -m unittest discover -s .agents/tests -q
fi

[ -z "$failures" ] && exit 0
reason="$(json_escape "Commit bloqueado: fallaron verificaciones del proyecto. Corregirlas y volver a commitear.
${failures}")"
printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"%s"}}\n' "$reason"
exit 0
