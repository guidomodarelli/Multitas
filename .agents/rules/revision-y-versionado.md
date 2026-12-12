# Regla: commit y push automáticos

## Autorización permanente

El usuario otorga autorización completa y permanente para hacer **commit y push de los cambios solicitados en este proyecto**, al repositorio configurado `https://github.com/guidomodarelli/Redaccion-de-actas`. Esta autorización se aplica en Claude Code y Codex, a los turnos actuales y futuros, hasta que el usuario la revoque o limite. Incluye cambios pequeños, organización de archivos, escritos, análisis, reglas, skills, scripts y `AGENTS.md`.

- **El versionado al cierre está automatizado en los hooks de Claude Code y Codex.** La revisión del usuario no condiciona la ejecución.
- No pedir autorización para hacer commit ni push: ni con la herramienta de preguntas, ni en texto, ni como requisito de revisión previa del usuario.
- Si el usuario pide dejar cambios locales o hacer solo commit, pausar el hook antes de editar con `git config --local versionado.automatico false`. Se reactiva con `git config --local --unset versionado.automatico` cuando corresponda volver a publicar.
- No incluir cambios ajenos al encargo ni publicar credenciales. Respetar los archivos excluidos por `.gitignore` y el remoto autorizado.
- Esta autorización no elimina restricciones de las herramientas ni habilita eludir un bloqueo automático, como el hook que bloquea el commit si fallan las verificaciones. Si una operación queda bloqueada, informar la acción, el motivo y el estado del trabajo, sin simular que se completó.

## Versionado al cierre

`UserPromptSubmit` registra si el árbol de trabajo estaba limpio al ingresar el pedido. Si lo estaba, `Stop` ejecuta el versionado en `master`, salvo en modo de planificación o si el versionado automático está pausado. Usar un solo turno de escritura a la vez en cada copia de trabajo.

El script ejecuta los controles de rutas, paridad, escritos y tests antes de preparar los archivos. Respeta `.gitignore`, omite commits vacíos y deja el commit local disponible si falla la publicación. Antes de subir, valida las URL de fetch y push de `origin`, actualiza su referencia a `master` y comprueba que el push sea un avance directo. Si hay divergencia, deja el push pendiente para integrar y verificar los cambios. El hook informa los resultados y no cambia el remoto ni solicita credenciales.

Si el turno empezó con cambios pendientes, el hook los deja en la copia de trabajo para respetar su alcance. Cuando todos estén autorizados, se pueden versionar y publicar con `python .agents/scripts/versionar_cambios.py --pendientes` desde la raíz o con `bash .agents/hooks/versionar-cambios.sh --pendientes`. El mismo comando retoma una publicación pendiente después de resolver su bloqueo.

Codex requiere revisar y confiar en las nuevas definiciones de hook desde su interfaz. El proyecto no cambia esa confianza.

## Sincronización con el remoto

Claude Code (`.claude/settings.json`) y Codex (`.codex/hooks.json`) ejecutan `.agents/hooks/sincronizar-remoto.sh` al abrir, retomar o limpiar la conversación (`SessionStart`) y antes de cada pedido (`UserPromptSubmit`). En Windows, Codex usa `ejecutar-hook.ps1` y Git Bash. La copia del cliente debe estar en `master` con seguimiento de `origin/master`, acceso al repositorio y los hooks habilitados y autorizados. Una rama de desarrollo sigue su propio remoto.

- Consultar e integrar en el mismo evento. Hacer hasta dos intentos separados por un segundo, con un límite de red por intento de 12 segundos al iniciar y 3 segundos por pedido. Si fallan ambos, avisar, continuar con la copia local y reintentar en el próximo evento. Con el proyecto cerrado no se ejecutan tareas.
- Si no hay novedades, guardar silencio. Al actualizar, informar la versión, la hora local y un resumen por área sin rutas, datos de expedientes ni títulos de commits. Al publicar una versión del sistema, agregar al inicio de `.agents/novedades.md` un título `# X.Y.Z` y hasta tres viñetas breves en lenguaje simple. El identificador corto de Git distingue cada revisión, incluso si solo cambiaron expedientes. Una sesión nueva permite cargar cambios de configuración e instrucciones.
- Permitir el avance directo con ediciones locales compatibles. Nunca aplicar un guardado temporal automático ni sobrescribir archivos ignorados. Si las ramas divergieron, hacer rebase solo con el árbol limpio y tras comprobar colisiones con archivos locales. Abortar si hay conflictos y avisar. Si hay una operación en curso o falta configurar el seguimiento, conservar la copia local e informar el impedimento.
- Para consultar la versión, la fecha de la última integración automática registrada en esa copia, la rama, la conectividad y los commits pendientes, ejecutar `bash .agents/hooks/sincronizar-remoto.sh --diagnostico`. Actualiza referencias sin integrar archivos. El estado queda en el directorio interno de Git. El bloqueo identifica equipo, PID, inicio e intento. Solo una sesión puede recuperar la marca de un proceso local comprobado como inexistente. El diagnóstico bajo bloqueo informa su estado sin retirarlo. Ante un bloqueo indeterminado de la versión anterior, verificar que no quede otra sincronización antes de retirar únicamente el directorio vacío indicado por `git rev-parse --git-path sincronizacion/lock`.

El versionado al cierre verifica el remoto por separado antes del push. La sincronización funciona sin Python y no modifica la confianza del usuario.

## Evidencia y cierre de issues

- Revisar la issue, todas sus subissues y sus descendientes. Inventariar los requisitos del texto, las casillas de trabajo y cada fila de las matrices de aceptación, pruebas y cierre. Separar las opciones excluyentes del tipo de cambio de las tareas.
- Asociar en GitHub cada issue y subissue con los PR que implementan su alcance. Comprobar la relación en «Development», incluso después de integrar el PR. Mientras falten criterios, evitar palabras de cierre automático y asociaciones que cierren la issue al integrar. Registrar la referencia y completar el vínculo tras la integración cuando corresponda.
- Registrar junto a cada criterio el resultado observado, el entorno y una evidencia reproducible que identifique la versión examinada, la prueba, el informe o el archivo pertinente. Usar datos sintéticos o anonimizados, sin incluir información privada, claves ni enlaces de acceso. Un resultado global de la suite no acredita cada criterio por separado.
- Marcar una casilla solo cuando estén acreditadas **todas** sus condiciones. Conservar cada pendiente sin marcar, indicar qué falta y por qué, y volver a verificar al completarlo. Una simulación solo acredita el escenario simulado. No omitir, reemplazar ni debilitar criterios para conseguir el cierre.
- Cerrar una issue o declararla terminada solo cuando todos sus requisitos, matrices, criterios de aceptación y cierre y listas de tareas tengan evidencia satisfactoria y todas sus subissues se hayan completado y verificado. La misma regla se aplica a cada nivel de la jerarquía. El commit, la integración de un PR o la entrega de una versión de ensayo son hitos independientes. Comprobar en GitHub las marcas, los vínculos, la evidencia y el estado después de publicar los cambios.
