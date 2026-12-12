# Estado privado de cada copia de trabajo. No guardar rutas, mensajes de commits ni URL.
release_file=.agents/novedades.md

sync_status() {
  local last_update="sin registro" version
  if [ -f "$state_directory/actualizacion" ]; then
    IFS= read -r last_update < "$state_directory/actualizacion"
  fi
  version="$(git rev-parse --short HEAD)" || return 1
  local release pattern='^# ([0-9]+\.[0-9]+\.[0-9]+)$'
  release="$(git show "HEAD:$release_file" 2>/dev/null | head -n 1)"
  if [[ "$release" =~ $pattern ]]; then
    version="${BASH_REMATCH[1]} ($version)"
  fi
  printf 'Versión instalada %s. Última actualización automática %s.' "$version" "$last_update"
}

# Resumen por áreas, incluso para commits automáticos sin un título descriptivo.
change_summary() {
  local path notes="" rules="" pdf="" analysis="" deadlines="" system="" cases="" other=""
  while IFS= read -r -d '' path; do
    case "$path" in
      "$release_file")
        notes="$(git show "$2:$release_file" 2>/dev/null | awk '/^# / && NR > 1 {exit} /^- / && count++ < 3 {printf " %s", substr($0, 3)}')"
        ;;
      juzgados/*) cases=" Se actualizó la documentación de expedientes." ;;
      .agents/skills/generar-pdf/*) pdf=" Cambió la generación de PDF." ;;
      .agents/skills/calcular-plazos/*) deadlines=" Se actualizó el cálculo de plazos." ;;
      .agents/skills/analizar-acta/*|.agents/skills/verificar-normativa/*)
        analysis=" Se actualizó el análisis de actas o la verificación normativa." ;;
      .agents/skills/redactar-descargo/*|.agents/rules/redaccion-escrito.md)
        rules=" Cambiaron las pautas de redacción de descargos." ;;
      .agents/hooks/*|.codex/*|.claude/settings.json)
        system=" Cambió la automatización. Abrí una sesión nueva y revisá los permisos si se solicitan." ;;
      *) other=" Se actualizaron otros archivos del proyecto." ;;
    esac
  done < <(git diff --no-renames --name-only -z "$1...$2" --)
  if [ -n "$notes" ]; then
    printf '%s' "$notes$cases$system"
    return
  fi
  printf '%s' "$rules$pdf$analysis$deadlines$cases$other$system"
}
