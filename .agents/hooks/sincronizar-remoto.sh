#!/usr/bin/env bash
# Claude Code y Codex ejecutan este hook antes de trabajar. Compatible con Bash 3.2.
event="${1:-SessionStart}"
hook_directory="$(dirname "${BASH_SOURCE[0]}")"
source "$hook_directory/comun.sh"
source "$hook_directory/estado-sincronizacion.sh"

# Dos intentos dentro del presupuesto del hook. Cualquier evento posterior vuelve a consultar.
attempt_seconds=3
[ "$event" = UserPromptSubmit ] || attempt_seconds=12
attempt_limit=2

report() {
  local message
  if [ "$event" = --diagnostico ]; then
    printf '%s\n' "$1" >&2
    exit 1
  fi
  message="$(json_escape "Sincronización con el remoto: $1")"
  printf '{"systemMessage":"%s","hookSpecificOutput":{"hookEventName":"%s","additionalContext":"%s"}}\n' "$message" "$event" "$message"
  exit 0
}

# En macOS puede faltar GNU timeout. El vigilante solo puede detener el fetch, nunca la integración.
fetch_once() {
  local fetch_pid watchdog_pid result
  local command=(git fetch --quiet --no-tags --no-recurse-submodules "$remote" "$refspec")
  if command -v timeout >/dev/null 2>&1; then
    timeout -k 1 "$attempt_seconds" "${command[@]}"
    return
  fi
  "${command[@]}" &
  fetch_pid=$!
  (sleep "$attempt_seconds" && kill "$fetch_pid") &
  watchdog_pid=$!
  wait "$fetch_pid"
  result=$?
  kill "$watchdog_pid" 2>/dev/null
  wait "$watchdog_pid" 2>/dev/null
  return "$result"
}

refresh_remote() {
  local attempt
  export GIT_TERMINAL_PROMPT=0 GCM_INTERACTIVE=never
  export GIT_SSH_COMMAND="${GIT_SSH_COMMAND:-$(git config --get core.sshCommand || echo ssh)} -o BatchMode=yes"
  for ((attempt=1; attempt<=attempt_limit; attempt++)); do
    if fetch_once </dev/null >/dev/null 2>&1; then
      return 0
    fi
    [ "$attempt" -eq "$attempt_limit" ] || sleep 1
  done
  report "No se pudo consultar el remoto tras $attempt_limit intentos. Revisá la conexión y el acceso a Git. Se reintentará en el próximo pedido. $(sync_status)"
}

check_operations() {
  local operation
  for operation in MERGE_HEAD CHERRY_PICK_HEAD REVERT_HEAD rebase-merge rebase-apply sequencer versionar-cambios.lock; do
    if [ -e "$(git rev-parse --git-path "$operation")" ]; then
      report "Hay una operación de Git o de publicación en curso. Se reintentará en el próximo pedido."
    fi
  done
}

# Un rebase puede sobrescribir archivos ignorados aunque git status esté limpio.
# Revisar también los directorios padre antes de pasar al árbol remoto.
check_rebase_paths() {
  local path parent
  git diff --no-renames --diff-filter=A --name-only -z HEAD "$1" -- > "$state_directory/lock/altas" ||
    report "No se pudieron verificar los archivos entrantes."
  while IFS= read -r -d '' path; do
    if [ -e "$path" ] || [ -L "$path" ]; then
      report "Actualización pendiente. Una ruta nueva coincide con un archivo o una carpeta local."
    fi
    parent="$path"
    while [[ "$parent" = */* ]]; do
      parent="${parent%/*}"
      if [ -L "$parent" ] || { [ -e "$parent" ] && [ ! -d "$parent" ]; }; then
        # El remoto puede reemplazar un archivo versionado por una carpeta.
        git --literal-pathspecs ls-files --error-unmatch -- "$parent" >/dev/null 2>&1 ||
          report "Actualización pendiente. Una carpeta entrante coincide con un archivo local."
      fi
    done
  done < "$state_directory/lock/altas"
}

integrate() {
  local target="$1"
  if git merge-base --is-ancestor HEAD "$target"; then
    # Git comprueba el índice y el árbol juntos. Nunca ocultar cambios ni pisar archivos ignorados.
    git -c merge.autoStash=false merge --ff-only --no-overwrite-ignore "$target" >/dev/null 2>&1 ||
      report "Actualización pendiente. Git no pudo avanzar sin riesgo para los archivos locales. Revisá git status y los cambios sin commitear."
  else
    # Con historial divergente solo se reubican commits sobre un árbol limpio.
    local status
    status="$(git status --porcelain)" || report "No se pudo comprobar el estado de Git."
    [ -z "$status" ] || report "Hay commits divergentes y cambios sin commitear. Guardá tu trabajo antes de sincronizar."
    git merge-base HEAD "$target" >/dev/null || report "Los historiales no tienen una base común. Revisá el remoto."
    check_rebase_paths "$target"
    if ! git -c rebase.autoStash=false rebase --quiet "$target" >/dev/null 2>&1; then
      if [ -d "$(git rev-parse --git-path rebase-merge)" ] || [ -d "$(git rev-parse --git-path rebase-apply)" ]; then
        git rebase --abort >/dev/null 2>&1 || report "No se pudo cancelar la integración. Revisá git status antes de continuar."
        report "Hubo conflictos y se abortó el rebase. Se conservó el trabajo local."
      fi
      report "Git no pudo integrar los commits locales. Revisá git status."
    fi
  fi
}

synchronize() {
  local branch upstream remote refspec target summary updated
  cd_repository_root || report "Abrí la carpeta del proyecto clonada con Git."
  branch="$(git symbolic-ref --quiet --short HEAD)" || report "Seleccioná una rama de Git antes de sincronizar."
  upstream="$(git rev-parse --symbolic-full-name '@{u}' 2>/dev/null)" || report "La rama no tiene seguimiento remoto. Revisá git branch -vv."
  remote="$(git config --get "branch.$branch.remote")"
  refspec="$(git config --get "branch.$branch.merge"):$upstream"
  [[ "$upstream" = refs/remotes/* && -n "$remote" ]] || report "Configurá una rama de seguimiento remota."
  if [ "$branch" = master ] && [ "$upstream" != refs/remotes/origin/master ]; then
    report "La rama master debe seguir origin/master. Revisá git branch -vv."
  fi
  state_directory="$(git rev-parse --git-path sincronizacion)" || report "No se pudo localizar el estado local de Git."
  mkdir -p "$state_directory" || report "Revisá los permisos de escritura de Git."
  mkdir "$state_directory/lock" 2>/dev/null || report "Hay otra sincronización en curso. Si persiste, revisá el bloqueo en Git."
  trap 'rm -f "$state_directory/lock/altas" && rmdir "$state_directory/lock"' EXIT
  check_operations
  refresh_remote
  target="$(git rev-parse --verify "$upstream^{commit}")" || report "No se encontró el commit remoto."
  if [ "$event" = --diagnostico ]; then
    printf 'Conexión correcta. Rama %s, seguimiento %s. %s Commits remotos pendientes %s.\n' \
      "$branch" "${upstream#refs/remotes/}" "$(sync_status)" "$(git rev-list --count "HEAD..$target")"
    exit 0
  fi
  if git merge-base --is-ancestor "$target" HEAD; then
    exit 0
  fi
  check_operations
  summary="$(change_summary HEAD "$target")"
  integrate "$target"
  updated="$(date '+%Y-%m-%d %H:%M:%S %z')"
  printf '%s\n' "$updated" > "$state_directory/actualizacion" || report "Proyecto actualizado. No se pudo registrar la fecha local."
  report "Copia actualizada. $(sync_status)$summary"
}

# Cargar todas las funciones antes de que Git pueda actualizar este mismo archivo.
synchronize
