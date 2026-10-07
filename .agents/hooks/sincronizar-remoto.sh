#!/usr/bin/env bash
# Hook compartido por Claude Code (.claude/settings.json) y Codex (.codex/hooks.json) que mantiene la rama al día
# con el remoto. Se registra en dos eventos y recibe el nombre del evento como argumento:
#   - SessionStart (al abrir, retomar o limpiar una conversación): hace "git fetch" en el momento e informa siempre.
#   - UserPromptSubmit (en cada mensaje del usuario): no espera a la red. Integra lo que trajo el fetch anterior
#     y lanza un nuevo "git fetch" en segundo plano para el próximo mensaje. Solo habla si hay algo que informar.
# El fetch en segundo plano no toca el árbol de trabajo; el rebase siempre es sincrónico y local, para no cambiar
# archivos mientras el agente los edita. No usa opciones "async" de un solo agente: funciona igual en los dos.
# En Windows, Codex lo ejecuta a través de .agents/hooks/ejecutar-hook.ps1, que busca el bash de Git para Windows.
#
# Nunca bloquea (siempre sale con 0) y nunca deja el repositorio a medio rebase:
#   - con cambios sin commitear o un rebase en curso, no integra nada y avisa cuántos commits remotos faltan;
#   - si el rebase tiene conflictos, lo aborta y la rama queda como estaba.
# Informa con JSON: "systemMessage" para el usuario y "additionalContext" para el agente.
# Solo depende de git y bash (no asume jq ni Python).

EVENT_NAME="${1:-SessionStart}"
QUIET_EVENT="UserPromptSubmit"
FETCH_TIMEOUT_SECONDS=60

# shellcheck source=comun.sh
source "$(dirname "${BASH_SOURCE[0]}")/comun.sh"

report() {
  local message
  message="$(json_escape "Sincronización con el remoto: $1")"
  printf '{"systemMessage":"%s","hookSpecificOutput":{"hookEventName":"%s","additionalContext":"%s"}}\n' "$message" "$EVENT_NAME" "$message"
  exit 0
}

# En UserPromptSubmit, las situaciones sin novedades se omiten en silencio.
report_unless_quiet() {
  [ "$EVENT_NAME" = "$QUIET_EVENT" ] && exit 0
  report "$1"
}

rebase_in_progress() {
  [ -d "$(git rev-parse --git-path rebase-merge)" ] || [ -d "$(git rev-parse --git-path rebase-apply)" ]
}

# Evita que la sesión quede esperando una contraseña o la confirmación de una clave SSH.
fetch_from_remote() {
  local ssh_command
  ssh_command="$(git config --get core.sshCommand || echo ssh) -o BatchMode=yes"
  GIT_TERMINAL_PROMPT=0 timeout "$FETCH_TIMEOUT_SECONDS" git -c core.sshCommand="$ssh_command" fetch --quiet
}

cd_repository_root || exit 0

branch="$(git symbolic-ref --quiet --short HEAD)" || report_unless_quiet "omitida: el repositorio no está en una rama (HEAD separado)."
upstream="$(git rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2>/dev/null)" || report_unless_quiet "omitida: la rama $branch no tiene rama remota de seguimiento."

if [ "$EVENT_NAME" = "$QUIET_EVENT" ]; then
  # Desacoplado y sin heredar la salida, para que el agente no espere a que termine.
  (fetch_from_remote >/dev/null 2>&1 </dev/null &)
elif ! output="$(fetch_from_remote 2>&1)"; then
  report "no se pudo consultar $upstream (sin conexión o sin acceso); se sigue con la copia local. Detalle: $(printf '%s' "$output" | head -n 2)"
fi

behind="$(git rev-list --count "HEAD..$upstream" 2>/dev/null || echo 0)"
if [ "$behind" = "0" ]; then
  report_unless_quiet "$branch ya estaba al día con $upstream."
fi

[ "$behind" = "1" ] && commits_text="1 commit nuevo" || commits_text="$behind commits nuevos"
if rebase_in_progress; then
  report "$upstream tiene $commits_text, pero hay un rebase en curso: resolverlo antes de traer cambios."
fi
if ! git diff --quiet 2>/dev/null || ! git diff --cached --quiet 2>/dev/null; then
  report "$upstream tiene $commits_text que no se trajeron porque hay cambios sin commitear en $branch. Commitearlos y sincronizar antes de seguir o de hacer push."
fi

if ! output="$(git rebase --quiet "$upstream" 2>&1)"; then
  rebase_in_progress && git rebase --abort >/dev/null 2>&1
  report "falló al integrar $upstream (conflictos); se abortó el rebase y $branch quedó como estaba. Detalle: $(printf '%s' "$output" | head -n 3)"
fi
report "$branch actualizada desde $upstream ($commits_text)."
