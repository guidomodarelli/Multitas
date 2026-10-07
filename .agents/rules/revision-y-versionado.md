# Regla: revisión de cambios, commit y push

## Autorización permanente

El usuario otorga autorización completa y permanente para hacer **commit y push de los cambios solicitados en este proyecto**, al repositorio configurado `git@github.com:consultoriojuridicoo/Redaccion-de-actas.git`. Esta autorización se aplica en Claude Code y Codex, a los turnos actuales y futuros, hasta que el usuario la revoque o limite.

- **Al terminar un encargo no se pregunta al usuario si los cambios están bien, si los revisó ni si quiere versionarlos.** Se informa lo que se hizo y se hacen commit y push directamente.
- No pedir nuevamente autorización explícita para hacer commit ni push: tampoco mediante la herramienta de preguntas, en texto ni como requisito de revisión previa del usuario.
- Después de completar y verificar el trabajo solicitado, hacer commit y push sin esperar otra respuesta. Incluye cambios pequeños, organización de archivos, escritos, análisis, reglas, skills, scripts y `AGENTS.md`.
- La revisión del usuario no es una condición para versionar. Si solicita ajustes, resolverlos y versionar el resultado; si pide expresamente dejar cambios locales, solo commit, no publicar o esperar, respetar esa indicación.
- No incluir cambios ajenos al encargo ni publicar credenciales. Respetar los archivos excluidos por `.gitignore` y el remoto autorizado.
- Esta autorización no elimina restricciones de las herramientas ni habilita eludir un bloqueo automático. Si una operación queda bloqueada, informar la acción, el motivo y el estado del trabajo, sin simular que se completó.

## Verificaciones y ejecución

1. Completar los cambios y comprobar su resultado antes de versionar.
2. Ejecutar `python .agents/scripts/verificar_rutas.py`, `python .agents/scripts/verificar_paridad.py` y `python .agents/scripts/verificar_escritos.py`, y, si se modificó un script, los tests con `python -m unittest discover -s .agents/tests`. Si algo falla, corregir antes del commit. Los hooks de commit de Claude Code y Codex bloquean el `git commit` si alguna verificación falla (ver `AGENTS.md`).
3. Si se modificó código (scripts `.py`, `.ps1` o `.sh`), revisar y simplificar el código cambiado. No hace falta para documentos ni tests.
4. Revisar el diff y preparar únicamente los cambios del encargo. Crear un commit con mensaje en español: título en imperativo y descripción del motivo, detalles relevantes e impacto.
5. Sincronizar la rama con el remoto antes del push, resolviendo los conflictos del trabajo autorizado. No subir una rama que siga desactualizada. Si la sincronización trajo commits nuevos, volver a ejecutar las verificaciones del paso 2 sobre el resultado antes del push; si alguna falla, corregirla y commitear la corrección antes de subir.
6. Hacer push a la rama correspondiente del remoto autorizado. Nunca hacer `push --force`. Si el push falla, informar el error y no reintentar con otra clave, otro destino ni otra configuración.
7. Verificar el resultado y comunicar el identificador del commit, la rama y si el push quedó completo o pendiente.

Si no hubo cambios, no crear un commit vacío ni pedir autorización de versionado. Las preguntas exigidas por otras reglas, por ejemplo para generar PDF, conservan su alcance; no deben usarse para volver a pedir permiso de commit o push.

## Sincronización al iniciar la conversación

Al iniciar una conversación nueva (o después de `/clear`), el hook `SessionStart` ejecuta `.agents/hooks/pull-rebase-al-iniciar.sh`, que hace `git pull --rebase` sobre la rama actual. Está configurado para los dos agentes:

- **Claude Code:** `.claude/settings.json`.
- **Codex:** `.codex/hooks.json`. En Windows lo ejecuta a través de `.agents/hooks/ejecutar-hook.ps1`, que busca el bash de Git para Windows.

El hook nunca bloquea la sesión y no deja el repositorio a medio rebase:

- si hay cambios sin commitear, un rebase en curso o la rama no tiene remoto, no hace el pull;
- si el rebase tiene conflictos o el remoto no responde, lo aborta y la rama queda como estaba;
- informa el resultado al usuario y al agente.

Si el hook avisa que no pudo sincronizar, el agente lo menciona al usuario al empezar y **no hace push** hasta que la rama esté al día con el remoto. El script solo depende de git y bash; si se modifica, debe seguir sin depender de `jq` ni de Python (ver `entorno.md`). Funciona con cualquier directorio de trabajo dentro del repositorio, porque Codex ejecuta el hook en el directorio de la sesión.
