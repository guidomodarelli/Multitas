# Regla: revisión de cambios, commit y push

En **cada turno en el que el agente cree, modifique, mueva, renombre o elimine archivos del proyecto**, después de completar y verificar el trabajo y **antes de enviar la respuesta final**, debe llamar a la **herramienta de preguntas disponible** (`AskUserQuestion` en Claude Code; `request_user_input_async` en Codex, o `request_user_input` cuando esté disponible y permita este tipo de consulta; ver `AGENTS.md`) para preguntar:

1. **Si ya revisó los cambios solicitados.** Opciones, por ejemplo:
   - "Sí, están bien";
   - "Todavía no los revisé";
   - "Necesito ajustes".
2. **Si quiere hacer commit y push.** Opciones, por ejemplo:
   - "Commit y push";
   - "Solo commit";
   - "Ni commit ni push por ahora".

Las dos preguntas van en una misma llamada a la herramienta de preguntas. Si en el mismo turno corresponde preguntar por el PDF (ver `formato-salida.md`), esa pregunta se suma a la misma llamada.

## Comprobación obligatoria antes de cerrar el turno

- La obligación incluye cambios pequeños, traslados de archivos, ajustes de reglas y modificaciones de este mismo archivo o de `AGENTS.md`. No depende de la magnitud del cambio.
- Una pregunta o aprobación de un turno anterior no cubre cambios nuevos. Después de cada turno con nuevos cambios, volver a presentar ambas preguntas sobre el estado actualizado, salvo las excepciones expresas de «Cuándo no se pregunta».
- No alcanza con escribir «sin commit ni push», ofrecer hacerlo más adelante ni hacer las preguntas solo en el mensaje final cuando hay una herramienta disponible. Debe existir una llamada efectiva a la herramienta en el turno actual antes del mensaje final.
- Primero completar el trabajo y sus verificaciones; después presentar las preguntas. Indicar brevemente que las exige esta regla del proyecto y qué cambios se someten a revisión.
- Con una herramienta asíncrona, enviar la llamada antes del mensaje final y dejar la decisión pendiente. La falta de respuesta, el tiempo transcurrido y una opción preseleccionada no autorizan commit ni push. Se puede informar que el trabajo solicitado terminó, sin ejecutar el versionado pendiente.
- Si ninguna herramienta de preguntas apropiada está disponible, aplicar la alternativa en texto de `AGENTS.md`, explicar la limitación y esperar una respuesta explícita antes de versionar. No cambiar de modo ni inventar una llamada a una herramienta para simular el cumplimiento.

## Qué hacer con la respuesta

- **"Necesito ajustes" o "Todavía no los revisé":** no se hace commit ni push, aunque se haya elegido esa opción en la segunda pregunta. Se esperan las indicaciones del usuario.
- **"Sí, están bien" + "Commit y push" o "Solo commit":**
  - Antes del commit, ejecutar `python .agents/scripts/verificar_rutas.py` (largo y patrones de las rutas; ver `organizacion-casos.md`) y `python .agents/scripts/verificar_paridad.py` (paridad entre Claude Code y Codex; ver `AGENTS.md`). Si alguno falla, corregir antes de commitear.
  - Antes del commit, si se modificó código (scripts `.py`, `.ps1` o `.sh`), ejecutar la simplificación del código cambiado. No hace falta para documentos ni tests.
  - Commit con un mensaje en español: un título en imperativo y una descripción con el motivo, los detalles relevantes y el impacto.
  - Push solo si se eligió "Commit y push". Nunca hacer `push --force`. Si el push falla (por ejemplo, porque la clave SSH no tiene acceso al repositorio remoto), informar el error y no reintentar con otra clave ni con otra configuración.
- **"Ni commit ni push por ahora":** dejar los cambios sin commitear.

## Sincronización al iniciar la conversación

Al iniciar una conversación nueva (o después de `/clear`), el hook `SessionStart` ejecuta `.agents/hooks/pull-rebase-al-iniciar.sh`, que hace `git pull --rebase` sobre la rama actual. Está configurado para los dos agentes:

- **Claude Code:** `.claude/settings.json`.
- **Codex:** `.codex/hooks.json`. En Windows lo ejecuta a través de `.agents/hooks/ejecutar-hook.ps1`, que busca el bash de Git para Windows.

El hook nunca bloquea la sesión y no deja el repositorio a medio rebase:

- si hay cambios sin commitear, un rebase en curso o la rama no tiene remoto, no hace el pull;
- si el rebase tiene conflictos o el remoto no responde, lo aborta y la rama queda como estaba;
- informa el resultado al usuario y al agente.

Si el hook avisa que no pudo sincronizar, el agente lo menciona al usuario al empezar y **no hace push** hasta que la rama esté al día con el remoto. El script solo depende de git y bash; si se modifica, debe seguir sin depender de `jq` ni de Python (ver `entorno.md`). Funciona con cualquier directorio de trabajo dentro del repositorio, porque Codex ejecuta el hook en el directorio de la sesión.

## Cuándo no se pregunta

- Si en el turno no se modificó ningún archivo del proyecto (consultas, explicaciones, análisis sin cambios en archivos).
- Si el usuario ya pidió el commit o el push de forma explícita en ese mismo mensaje: se hace lo pedido sin volver a preguntar.
