#!/usr/bin/env bash
# Funciones compartidas por los hooks de .agents/hooks/ (se incluyen con "source").
# Solo dependen de bash: no usar jq ni Python aquí (ver .agents/rules/entorno.md).

# Escapa un texto para insertarlo entre comillas en un JSON (barras, comillas y saltos de línea).
json_escape() {
  local text="$1"
  text="${text//\\/\\\\}"
  text="${text//\"/\\\"}"
  text="${text//$'\t'/ }"
  text="${text//$'\n'/\\n}"
  text="${text//$'\r'/}"
  printf '%s' "$text"
}

# Va a la raíz del repositorio. Claude Code define CLAUDE_PROJECT_DIR; Codex ejecuta los hooks en el cwd
# de la sesión, que puede ser una subcarpeta. Devuelve 1 si no hay un repositorio git.
cd_repository_root() {
  cd "${CLAUDE_PROJECT_DIR:-.}" 2>/dev/null || return 1
  git rev-parse --is-inside-work-tree >/dev/null 2>&1 || return 1
  cd "$(git rev-parse --show-toplevel)" || return 1
}
