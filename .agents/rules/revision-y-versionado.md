# Regla: commit y push automáticos

## Autorización permanente

El usuario otorga autorización completa y permanente para hacer **commit y push de los cambios solicitados en este proyecto**, al repositorio configurado `git@github.com:consultoriojuridicoo/Redaccion-de-actas.git`. Esta autorización se aplica en Claude Code y Codex, a los turnos actuales y futuros, hasta que el usuario la revoque o limite. Incluye cambios pequeños, organización de archivos, escritos, análisis, reglas, skills, scripts y `AGENTS.md`.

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

El hook `.agents/hooks/sincronizar-remoto.sh` mantiene la rama al día aunque el usuario continúe una conversación sin abrir otra. Se registra en dos eventos, con el nombre del evento como argumento:

- **`SessionStart`** (matcher `startup|resume|clear`: al abrir, retomar o limpiar una conversación): hace `git fetch` en el momento, integra los commits nuevos e informa siempre el resultado.
- **`UserPromptSubmit`** (en cada mensaje del usuario): no espera a la red. Integra lo que trajo el fetch anterior y lanza un `git fetch` nuevo en segundo plano, desacoplado del agente, para el mensaje siguiente. Solo informa si integró commits o si no pudo hacerlo. Los commits remotos se detectan, por lo tanto, con un mensaje de demora.

El fetch en segundo plano no toca el árbol de trabajo. El `rebase` siempre es sincrónico y local, para no cambiar archivos mientras el agente los edita. No se usan opciones asíncronas propias de un solo agente.

Está configurado para los dos agentes:

- **Claude Code:** `.claude/settings.json`.
- **Codex:** `.codex/hooks.json`. En Windows lo ejecuta a través de `.agents/hooks/ejecutar-hook.ps1`, que busca el bash de Git para Windows y le reenvía los argumentos.

El hook nunca bloquea la sesión y no deja el repositorio a medio rebase:

- si hay cambios sin commitear, un rebase en curso o la rama no tiene remoto, no integra nada y avisa cuántos commits remotos faltan;
- si el rebase tiene conflictos, lo aborta y la rama queda como estaba;
- si el remoto no responde al iniciar la sesión, sigue con la copia local y lo informa.

Si el hook avisa que no pudo sincronizar, el versionado verifica por su cuenta el estado remoto antes del push. El script de sincronización solo depende de git y bash y funciona desde cualquier subcarpeta del repositorio.
