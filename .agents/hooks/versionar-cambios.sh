#!/usr/bin/env bash
# Entrada común para Claude Code, Codex y uso manual.
source "$(dirname "${BASH_SOURCE[0]}")/comun.sh"
cd_repository_root || exit 1

for candidate in .venv/Scripts/python.exe .venv/bin/python python3 python py; do
  if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c "import sys; sys.exit(sys.version_info < (3, 10))" >/dev/null 2>&1; then
    exec "$candidate" -X utf8 .agents/scripts/versionar_cambios.py "$@"
  fi
done
if [ "$1" = "--hook" ]; then
  printf '%s\n' '{"systemMessage":"Versionado omitido: se requiere Python 3.10 o superior."}'
  exit 0
fi
echo 'Se requiere Python 3.10 o superior.' >&2
exit 1
