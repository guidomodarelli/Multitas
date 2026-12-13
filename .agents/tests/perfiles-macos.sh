#!/usr/bin/env bash
# Cuentas locales no privilegiadas del runner, sin crear cuentas ni alterar permisos de otros usuarios.
set -euo pipefail
test "${RUNNER_ENVIRONMENT:-}" = github-hosted && test "${RUNNER_OS:-}" = macOS && test "${GITHUB_ACTIONS:-}" = true || exit 1
base=$(mktemp -d /private/tmp/ensayo-zip.XXXXXXXX)
chmod 755 "$base"
cp "$RUNNER_TEMP/$ZIP_PROJECT.zip" "$base/entrega.zip"
chmod 644 "$base/entrega.zip"
cd "$base"
test "$(id -u nobody)" != "$(id -u _www)"
for account in nobody _www; do
  sudo -n install -d -m 755 -o "$account" "$base/$account"
  sudo -n -u "$account" env -i HOME="$base/$account" PATH=/usr/bin:/bin ZIP_PROJECT="$ZIP_PROJECT" bash -euc '
    cd "$HOME"
    mkdir -m 700 temporal
    export TMPDIR="$HOME/temporal"
    unzip -q ../entrega.zip
    cd "$ZIP_PROJECT"
    bash .agents/scripts/preparar.sh
    id -u > "$HOME/.multitas/datos/juzgados/prueba.txt"
  '
done
for account in nobody _www; do
  other=nobody
  if [ "$account" = nobody ]; then other=_www; fi
  sudo -n -u "$account" env -i HOME="$base/$account" PATH=/usr/bin:/bin bash -euc '
    marker=.multitas/datos/juzgados/prueba.txt
    test "$(cat "$HOME/$marker")" = "$(id -u)"
    if LC_ALL=C cat "$1/$marker" >/dev/null 2>"$HOME/denegado"; then exit 1; fi
    grep -q "Permission denied" "$HOME/denegado"
    echo "Documento propio intacto y lectura cruzada denegada."
  ' bash "$base/$other"
done
