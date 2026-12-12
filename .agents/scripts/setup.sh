#!/usr/bin/env bash
# Prepara el entorno para generar PDF en macOS y Linux: Python, pip, entorno virtual .venv y dependencias.
# No asume nada instalado: comprueba cada herramienta antes de usarla y elige la primera vía disponible.
#   - macOS: Homebrew si existe; si no, el paquete oficial de python.org.
#   - Linux: el gestor de paquetes del sistema si hay permisos de administrador; si no, uv en el directorio del usuario.
#   - Git Bash, MSYS o Cygwin en Windows: delega en .agents/scripts/setup.ps1.
# Compatible con el bash 3.2 de macOS. Se puede ejecutar varias veces sin efectos adversos.
set -euo pipefail

# Este script vive en <proyecto>/.agents/scripts/.
AGENTS_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROJECT_ROOT="$(cd "$AGENTS_ROOT/.." && pwd)"
VENV_PATH="$PROJECT_ROOT/.venv"
REQUIREMENTS_PATH="$AGENTS_ROOT/requirements.txt"
MINIMUM_PYTHON_VERSION="3.10"
PYTHON_INSTALL_VERSION="3.12.10"
PYTHON_INSTALL_MINOR="3.12"
PYTHON_ORG_MACOS_PKG_URL="https://www.python.org/ftp/python/$PYTHON_INSTALL_VERSION/python-$PYTHON_INSTALL_VERSION-macos11.pkg"
UV_INSTALL_SCRIPT_URL="https://astral.sh/uv/install.sh"
UV_EXECUTABLE="$HOME/.local/bin/uv"

fail() {
  echo "setup.sh: $1" >&2
  exit 1
}

has_command() {
  command -v "$1" >/dev/null 2>&1
}

case "$(uname -s)" in
  MINGW* | MSYS* | CYGWIN*)
    has_command powershell.exe || fail "en Windows se necesita powershell.exe para ejecutar .agents/scripts/setup.ps1."
    exec powershell.exe -NoProfile -ExecutionPolicy Bypass -File "$AGENTS_ROOT/scripts/setup.ps1"
    ;;
esac

python_meets_minimum() {
  "$1" -c "import sys; sys.exit(0 if sys.version_info >= tuple(map(int, '$MINIMUM_PYTHON_VERSION'.split('.'))) else 1)" 2>/dev/null
}

find_python() {
  local candidate
  for candidate in python3 python /usr/local/bin/python3 "/Library/Frameworks/Python.framework/Versions/$PYTHON_INSTALL_MINOR/bin/python3"; do
    if has_command "$candidate" && python_meets_minimum "$candidate"; then
      command -v "$candidate"
      return 0
    fi
  done
  if [ -x "$UV_EXECUTABLE" ]; then
    "$UV_EXECUTABLE" python find "$PYTHON_INSTALL_MINOR" 2>/dev/null && return 0
  fi
  return 1
}

# Prefijo para ejecutar con permisos de administrador: vacío si ya es root, "sudo" si existe; falla si no hay forma.
admin_prefix() {
  if [ "$(id -u)" -eq 0 ]; then
    echo ""
  elif has_command sudo; then
    echo "sudo"
  else
    return 1
  fi
}

download() {
  local url="$1" destination="$2"
  if has_command curl; then
    curl -fsSL "$url" -o "$destination"
  elif has_command wget; then
    wget -q "$url" -O "$destination"
  else
    fail "no hay curl ni wget para descargar $url. Instalar uno de los dos, o Python $MINIMUM_PYTHON_VERSION o superior, y volver a ejecutar."
  fi
}

install_python_macos() {
  if has_command brew; then
    echo "Instalando Python con Homebrew..."
    brew install "python@$PYTHON_INSTALL_MINOR"
    return
  fi
  local admin package_path
  admin="$(admin_prefix)" || fail "instalar el paquete oficial de Python requiere permisos de administrador (sudo)."
  package_path="$(mktemp -d)/python-$PYTHON_INSTALL_VERSION.pkg"
  echo "Descargando el paquete oficial de Python desde $PYTHON_ORG_MACOS_PKG_URL..."
  download "$PYTHON_ORG_MACOS_PKG_URL" "$package_path"
  echo "Instalando Python $PYTHON_INSTALL_VERSION (puede pedir la contraseña de administrador)..."
  $admin installer -pkg "$package_path" -target /
  rm -f "$package_path"
}

install_python_with_uv() {
  if [ ! -x "$UV_EXECUTABLE" ]; then
    local installer_path
    installer_path="$(mktemp)"
    echo "Instalando uv en el directorio del usuario desde $UV_INSTALL_SCRIPT_URL..."
    download "$UV_INSTALL_SCRIPT_URL" "$installer_path"
    sh "$installer_path"
    rm -f "$installer_path"
  fi
  echo "Instalando Python $PYTHON_INSTALL_MINOR con uv (sin permisos de administrador)..."
  "$UV_EXECUTABLE" python install "$PYTHON_INSTALL_MINOR"
}

install_python_linux() {
  local admin
  if admin="$(admin_prefix)"; then
    if has_command apt-get; then
      $admin apt-get update && $admin apt-get install -y python3 python3-venv python3-pip && return
    elif has_command dnf; then
      $admin dnf install -y python3 python3-pip && return
    elif has_command yum; then
      $admin yum install -y python3 python3-pip && return
    elif has_command zypper; then
      $admin zypper --non-interactive install python3 python3-pip && return
    elif has_command apk; then
      $admin apk add --no-cache python3 py3-pip && return
    elif has_command pacman; then
      $admin pacman -Sy --noconfirm python python-pip && return
    fi
  fi
  install_python_with_uv
}

install_python() {
  echo "Instalando Python $MINIMUM_PYTHON_VERSION o superior, pip y venv..."
  case "$(uname -s)" in
    Darwin) install_python_macos ;;
    Linux) install_python_linux ;;
    *) fail "sistema operativo no soportado: $(uname -s). Instalar Python $MINIMUM_PYTHON_VERSION o superior y volver a ejecutar." ;;
  esac
}

venv_python() {
  if [ -x "$VENV_PATH/bin/python" ]; then
    echo "$VENV_PATH/bin/python"
  else
    return 1
  fi
}

PYTHON_PATH="$(find_python)" || {
  install_python
  PYTHON_PATH="$(find_python)" || fail "se instaló Python pero no se lo encuentra. Abrir una terminal nueva y volver a ejecutar."
}

if ! venv_python >/dev/null; then
  echo "Creando el entorno virtual en $VENV_PATH..."
  # En Debian y Ubuntu, el módulo venv puede faltar aunque Python exista: se instala y se reintenta una vez.
  "$PYTHON_PATH" -m venv "$VENV_PATH" || {
    rm -rf "$VENV_PATH"
    install_python
    "$PYTHON_PATH" -m venv "$VENV_PATH"
  } || fail "no se pudo crear el entorno virtual en $VENV_PATH con $PYTHON_PATH."
fi

VENV_PYTHON="$(venv_python)" || fail "el entorno virtual $VENV_PATH no tiene un intérprete de Python."
"$VENV_PYTHON" -m ensurepip --upgrade >/dev/null
"$VENV_PYTHON" -m pip install --upgrade pip
"$VENV_PYTHON" -m pip install -r "$REQUIREMENTS_PATH"
"$VENV_PYTHON" -c 'import pymupdf, markdown; print("Entorno listo: PyMuPDF", pymupdf.VersionBind, "- Markdown", markdown.__version__)'
if [ "${DESCARGOS_OCR:-0}" = 1 ]; then
  "$VENV_PYTHON" "$AGENTS_ROOT/scripts/preparar_ocr.py"
fi
