#!/usr/bin/env bash
# Hook SessionStart compartido por Claude Code (.claude/settings.json) y Codex (.codex/hooks.json):
# trae los cambios del remoto con "git pull --rebase" al iniciar una conversación.
# En Windows, Codex lo ejecuta a través de .agents/hooks/ejecutar-hook.ps1, que busca el bash de Git para Windows.
# Nunca bloquea la sesión (siempre sale con 0) y nunca deja el repositorio a medio rebase:
#   - si hay cambios sin commitear, no hace el pull y lo avisa;
#   - si el rebase falla o tiene conflictos, lo aborta y lo avisa.
# Informa el resultado con JSON: "systemMessage" para el usuario y "additionalContext" para el agente.
# Solo depende de git y bash (no asume jq ni Python).

PULL_TIMEOUT_SECONDS=60

json_escape() {
  local text="$1"
  text="${text//\\/\\\\}"
  text="${text//\"/\\\"}"
  text="${text//$'\n'/ }"
  text="${text//$'\r'/ }"
  printf '%s' "$text"
}

report() {
  local message
  message="$(json_escape "git pull --rebase: $1")"
  printf '{"systemMessage":"%s","hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"%s"}}\n' "$message" "$message"
  exit 0
}

rebase_in_progress() {
  [ -d "$(git rev-parse --git-path rebase-merge)" ] || [ -d "$(git rev-parse --git-path rebase-apply)" ]
}

# Claude Code define CLAUDE_PROJECT_DIR; Codex ejecuta el hook en el cwd de la sesión, que puede ser una subcarpeta.
cd "${CLAUDE_PROJECT_DIR:-.}" 2>/dev/null || exit 0
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || exit 0
cd "$(git rev-parse --show-toplevel)" || exit 0

branch="$(git symbolic-ref --quiet --short HEAD)" || report "omitido: el repositorio no está en una rama (HEAD separado)."
upstream="$(git rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2>/dev/null)" || report "omitido: la rama $branch no tiene rama remota de seguimiento."

if rebase_in_progress; then
  report "omitido: hay un rebase en curso. Resolverlo antes de traer cambios."
fi
if ! git diff --quiet 2>/dev/null || ! git diff --cached --quiet 2>/dev/null; then
  report "omitido: hay cambios sin commitear en $branch. Commitearlos o descartarlos y traer los cambios a mano."
fi

# Evita que la sesión quede esperando una contraseña o la confirmación de una clave SSH.
ssh_command="$(git config --get core.sshCommand || echo ssh) -o BatchMode=yes"
before="$(git rev-parse HEAD)"
if ! output="$(GIT_TERMINAL_PROMPT=0 timeout "$PULL_TIMEOUT_SECONDS" git -c core.sshCommand="$ssh_command" pull --rebase --quiet 2>&1)"; then
  if rebase_in_progress; then
    git rebase --abort >/dev/null 2>&1
    report "falló por conflictos con $upstream; se abortó el rebase y $branch quedó como estaba. Detalle: $(printf '%s' "$output" | head -n 3)"
  fi
  report "falló al traer cambios de $upstream; $branch quedó como estaba. Detalle: $(printf '%s' "$output" | head -n 3)"
fi

after="$(git rev-parse HEAD)"
if [ "$before" = "$after" ]; then
  report "$branch ya estaba al día con $upstream."
fi
new_commit_count="$(git rev-list --count "$before..$after")"
if [ "$new_commit_count" = "1" ]; then
  report "$branch actualizada desde $upstream (1 commit nuevo)."
fi
report "$branch actualizada desde $upstream ($new_commit_count commits nuevos)."
