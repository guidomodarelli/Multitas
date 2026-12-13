#!/usr/bin/env bash
# Preparación no interactiva para el agente. Usar solo herramientas locales verificadas.
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
# Mantener el descriptor abierto en Bash. El cierre del proceso libera el bloqueo.
lock=.preparacion.lock
if [ -L "$lock" ]; then echo "El bloqueo de preparación no puede ser un enlace." >&2; exit 1; fi
exec 9>>"$lock"
if command -v flock >/dev/null 2>&1; then
  flock -n 9 || { echo "Ya hay otra preparación en esta carpeta. Reintentá al terminar." >&2; exit 1; }
elif command -v perl >/dev/null 2>&1; then
  perl -MFcntl=:flock -e '
    open my $lock, ">&=9" or die "No se pudo abrir el bloqueo de preparación.\n";
    flock($lock, LOCK_EX | LOCK_NB) or die "Ya hay otra preparación en esta carpeta. Reintentá al terminar.\n";
  '
else
  echo "Falta una herramienta de bloqueo. Prepará flock o Perl antes de reintentar." >&2
  exit 1
fi
if command -v sha256sum >/dev/null 2>&1; then
  verifier=(sha256sum)
elif command -v shasum >/dev/null 2>&1; then
  verifier=(shasum -a 256)
else
  echo "Falta sha256sum o shasum. No se descargó ninguna herramienta." >&2
  exit 1
fi
version=0.13.12
case "$(uname -s)-$(uname -m)" in
  Darwin-arm64)
    target=aarch64-apple-darwin
    checksum=d905e1a64548255c3ed1235fc933e5f7d0d5b7351d2b458c715d47577fe1412c ;;
  Darwin-x86_64)
    target=x86_64-apple-darwin
    checksum=ed4e96c5b2c69dc1d3f0866ad5e3b659eeb6bd3e0f2dcf60b7c7d8fa39e77e72
    export OPENSSL_DIR="$(brew --prefix openssl@3)"
    export OPENSSL_STATIC=1 ;;
  Linux-x86_64)
    target=x86_64-unknown-linux-gnu
    checksum=0bc2e0afabc7791518b20545e54bc5dec8c401b4063ce4b5060133a73210f8ee ;;
  *) echo "Preparación sin cobertura para este sistema o arquitectura." >&2; exit 1 ;;
esac
if [ -L .venv ]; then echo "Se encontró un enlace en el lugar del entorno privado." >&2; exit 1; fi
temporary=$(mktemp -d)
trap 'rm -r -- "$temporary"' EXIT
# Reservar espacio para la descarga y la extracción de uv antes de tocar el entorno.
minimum_kib=131072
for directory in "$temporary" . "$HOME"; do
  available=$(df -Pk "$directory" | awk 'END {print $4}')
  if [ "$available" -lt "$minimum_kib" ]; then
    echo "Falta espacio para preparar el entorno. Liberá espacio y volvé a intentar." >&2
    exit 1
  fi
done
archive="uv-$target.tar.gz"
curl -fsSL --retry 2 "https://github.com/astral-sh/uv/releases/download/$version/$archive" -o "$temporary/$archive" || {
  echo "No se pudo descargar uv. Revisá la conexión y el espacio disponible antes de reintentar." >&2
  exit 1
}
(cd "$temporary" && echo "$checksum  $archive" | "${verifier[@]}" -c - >&2)
tar -xzf "$temporary/$archive" -C "$temporary" "uv-$target/uv"
tool="$temporary/uv-$target/uv"
export UV_NO_CONFIG=1
if [ ! -x .venv/bin/python ]; then
  "$tool" venv --managed-python --python 3.13.18 .venv
fi
"$tool" pip install --python .venv/bin/python --require-hashes -r .agents/requisitos.txt
.venv/bin/python -B .agents/scripts/comprobar.py
