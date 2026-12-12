#!/usr/bin/env bash
# El nombre del subdirectorio es la identidad de una única ejecución. Solo quien
# logre retirar exactamente esa identidad puede recuperar el bloqueo abandonado.
release_lock() {
  rmdir "$owner_directory" 2>/dev/null || return
  rm -f "$state_directory/lock/altas" && rmdir "$state_directory/lock"
}

acquire_lock() {
  local lock="$state_directory/lock" host observed pid result pattern
  host="$(hostname 2>/dev/null || uname -n)" || report "No se pudo identificar el equipo."
  host="$(printf '%s' "$host" | git hash-object --stdin)" || report "No se pudo identificar el equipo."
  owner_directory="$lock/$host-$$-$(date +%s)-$RANDOM"
  if ! mkdir "$lock" 2>/dev/null; then
    [ -d "$lock" ] && [ ! -L "$lock" ] || report "No se pudo crear el bloqueo. Revisá los permisos de Git."
    pattern="^$host-([1-9][0-9]*)-[0-9]+-[0-9]+$"
    set -- "$lock"/*-*
    observed="$1"
    if [ "$#" -ne 1 ] || [ ! -d "$observed" ] || [[ ! "${observed##*/}" =~ $pattern ]]; then
      report "Bloqueo indeterminado. Verificá si hay otra sesión o si corresponde a una versión anterior."
    fi
    pid="${BASH_REMATCH[1]}"
    if result="$(LC_ALL=C kill -0 "$pid" 2>&1)"; then
      report "Hay una sincronización activa (PID $pid). Se reintentará en el próximo pedido."
    fi
    [[ "$result" = *"No such process"* ]] || report "Bloqueo indeterminado. No se pudo confirmar el cierre del proceso."
    [ "$event" != --diagnostico ] || report "Bloqueo abandonado. Se recuperará en el próximo pedido."
    rmdir "$observed" 2>/dev/null || report "Otra sesión está recuperando el bloqueo."
  fi
  mkdir "$owner_directory" || report "No se pudo registrar el propietario del bloqueo."
  trap release_lock EXIT
}
