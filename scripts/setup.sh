#!/usr/bin/env bash
# Prepara el entorno para generar PDF en macOS/Linux (y Git Bash): Python, pip, entorno virtual .venv y dependencias.
# Si falta Python, lo instala con el gestor de paquetes disponible. Se puede ejecutar varias veces sin efectos adversos.
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_PATH="$PROJECT_ROOT/.venv"
REQUIREMENTS_PATH="$PROJECT_ROOT/requirements.txt"
MINIMUM_PYTHON_VERSION="3.10"

fail() {
  echo "setup.sh: $1" >&2
  exit 1
}

find_python() {
  local candidate
  for candidate in python3 python; do
    if command -v "$candidate" >/dev/null 2>&1 &&
      "$candidate" -c "import sys; sys.exit(0 if sys.version_info >= tuple(map(int, '$MINIMUM_PYTHON_VERSION'.split('.'))) else 1)" 2>/dev/null; then
      command -v "$candidate"
      return 0
    fi
  done
  return 1
}

install_python() {
  echo "Instalando Python $MINIMUM_PYTHON_VERSION o superior, pip y venv..."
  if command -v brew >/dev/null 2>&1; then
    brew install python
  elif command -v apt-get >/dev/null 2>&1; then
    sudo apt-get update && sudo apt-get install -y python3 python3-venv python3-pip
  elif command -v dnf >/dev/null 2>&1; then
    sudo dnf install -y python3 python3-pip
  elif command -v pacman >/dev/null 2>&1; then
    sudo pacman -Sy --noconfirm python python-pip
  else
    fail "no se encontró Python $MINIMUM_PYTHON_VERSION o superior ni un gestor de paquetes conocido (brew, apt-get, dnf, pacman). Instalar Python desde https://www.python.org/downloads/ y volver a ejecutar."
  fi
}

venv_python() {
  if [ -x "$VENV_PATH/bin/python" ]; then
    echo "$VENV_PATH/bin/python"
  elif [ -x "$VENV_PATH/Scripts/python.exe" ]; then
    echo "$VENV_PATH/Scripts/python.exe"
  else
    return 1
  fi
}

PYTHON_PATH="$(find_python)" || {
  install_python
  PYTHON_PATH="$(find_python)" || fail "se instaló Python pero sigue sin estar en PATH. Abrir una terminal nueva y volver a ejecutar."
}

if ! venv_python >/dev/null; then
  echo "Creando el entorno virtual en $VENV_PATH..."
  # En Debian/Ubuntu, venv puede faltar aunque Python exista: se instala y se reintenta una vez.
  "$PYTHON_PATH" -m venv "$VENV_PATH" || { rm -rf "$VENV_PATH"; install_python; "$PYTHON_PATH" -m venv "$VENV_PATH"; } ||
    fail "no se pudo crear el entorno virtual en $VENV_PATH con $PYTHON_PATH."
fi

VENV_PYTHON="$(venv_python)" || fail "el entorno virtual $VENV_PATH no tiene un intérprete de Python."
"$VENV_PYTHON" -m ensurepip --upgrade >/dev/null
"$VENV_PYTHON" -m pip install --upgrade pip
"$VENV_PYTHON" -m pip install -r "$REQUIREMENTS_PATH"
"$VENV_PYTHON" -c 'import pymupdf, markdown; print("Entorno listo: PyMuPDF", pymupdf.VersionBind, "- Markdown", markdown.__version__)'
