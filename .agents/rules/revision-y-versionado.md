# Regla: revisión de cambios, commit y push

Cada vez que el agente modifica archivos del proyecto (escritos, análisis, reglas, skills, scripts o `AGENTS.md`), al cerrar el turno **pregunta al usuario con la **herramienta de preguntas** (`AskUserQuestion` en Claude Code, `request_user_input` en Codex; ver `AGENTS.md`)**:

1. **Si ya revisó los cambios solicitados.** Opciones, por ejemplo:
   - "Sí, están bien";
   - "Todavía no los revisé";
   - "Necesito ajustes".
2. **Si quiere hacer commit y push.** Opciones, por ejemplo:
   - "Commit y push";
   - "Solo commit";
   - "Ni commit ni push por ahora".

Las dos preguntas van en una misma llamada a la herramienta de preguntas. Si en el mismo turno corresponde preguntar por el PDF (ver `formato-salida.md`), esa pregunta se suma a la misma llamada.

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
