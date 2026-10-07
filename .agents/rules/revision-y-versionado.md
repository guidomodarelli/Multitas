# Regla: revisión de cambios, commit y push

## Confirmación del usuario en dos etapas

No hay autorización permanente para hacer commit ni push. Esta regla se aplica a Claude Code y Codex, a todos los cambios solicitados: escritos, análisis, organización de archivos, reglas, skills, scripts y `AGENTS.md`.

1. **Completar, verificar y presentar los cambios locales.** Explicar qué se cambió y ofrecer los archivos o el diff para su revisión. Preguntar si los cambios están bien y esperar la confirmación expresa del usuario. Si pide ajustes, realizarlos, verificarlos y presentar el resultado actualizado antes de continuar.
2. **Solo después de que el usuario confirme los cambios**, preguntar por separado: "¿Querés subir estos cambios a la nube (GitHub.com), haciendo commit y push al repositorio del proyecto?". Ofrecer las opciones "Sí, hacer commit y subir a GitHub" y "No, mantener los cambios locales". Esperar la respuesta antes de ejecutar commit o push.

- No juntar ambas confirmaciones en una sola pregunta ni preguntar por la subida antes de que el usuario apruebe los cambios.
- Confirmar que el trabajo está bien no autoriza a hacer commit ni push. La ausencia de respuesta tampoco autoriza ninguna de esas acciones.
- Para ambas etapas, usar la herramienta de preguntas apropiada: `AskUserQuestion` en Claude Code y `request_user_input_async` en Codex. Usar `request_user_input` solo cuando esté disponible y permita el tipo de consulta; en Codex no se usa para solicitudes de permiso. Si no hay una herramienta apropiada, preguntar en texto y esperar la respuesta según `AGENTS.md`.
- Si el usuario elige mantener los cambios locales, no hacer commit ni push. Si pide expresamente solo commit, respetar ese alcance y no subirlo.
- La autorización para subir se limita a los cambios concretos aprobados y al repositorio configurado `git@github.com:consultoriojuridicoo/Redaccion-de-actas.git`; no se extiende a cambios futuros.
- Si se modifica el contenido después de su aprobación, presentar el resultado actualizado y obtener nuevamente la confirmación correspondiente antes de publicarlo.
- No incluir cambios ajenos al encargo ni publicar credenciales. Respetar los archivos excluidos por `.gitignore`.
- La autorización del usuario no elimina restricciones de las herramientas ni habilita eludir un bloqueo automático. Si una operación queda bloqueada, informar la acción, el motivo y el estado del trabajo, sin simular que se completó.

## Verificaciones y ejecución

1. Completar los cambios y comprobar su resultado antes de presentarlos al usuario.
2. Ejecutar `python .agents/scripts/verificar_rutas.py`, `python .agents/scripts/verificar_paridad.py` y `python .agents/scripts/verificar_escritos.py`, y, si se modificó un script, los tests con `python -m unittest discover -s .agents/tests`. Si algo falla, corregir antes del commit. Los hooks de commit de Claude Code y Codex bloquean el `git commit` si alguna verificación falla (ver `AGENTS.md`).
3. Si se modificó código (scripts `.py`, `.ps1` o `.sh`), revisar y simplificar el código cambiado. No hace falta para documentos ni tests.
4. Revisar el diff y, únicamente después de las confirmaciones de la sección anterior, preparar los cambios aprobados y crear un commit con mensaje en español: título en imperativo y descripción del motivo, detalles relevantes e impacto.
5. Sincronizar la rama con el remoto antes del push, resolviendo los conflictos del trabajo autorizado. Si la resolución cambia el contenido aprobado, presentarlo nuevamente al usuario antes de publicar. No subir una rama que siga desactualizada. Si la sincronización trajo commits nuevos, volver a ejecutar las verificaciones del paso 2 sobre el resultado antes del push; si alguna falla, corregirla y commitear la corrección antes de subir.
6. Hacer push a la rama correspondiente del remoto autorizado. Nunca hacer `push --force`. Si el push falla, informar el error y no reintentar con otra clave, otro destino ni otra configuración.
7. Verificar el resultado y comunicar el identificador del commit, la rama y si el push quedó completo o pendiente.

Si no hubo cambios, no crear un commit vacío ni preguntar por la subida. Las preguntas exigidas por otras reglas, por ejemplo para generar PDF, conservan su alcance: confirmar o pedir un PDF no autoriza a hacer commit ni push.

## Sincronización al iniciar la conversación

Al iniciar una conversación nueva (o después de `/clear`), el hook `SessionStart` ejecuta `.agents/hooks/pull-rebase-al-iniciar.sh`, que hace `git pull --rebase` sobre la rama actual. Está configurado para los dos agentes:

- **Claude Code:** `.claude/settings.json`.
- **Codex:** `.codex/hooks.json`. En Windows lo ejecuta a través de `.agents/hooks/ejecutar-hook.ps1`, que busca el bash de Git para Windows.

El hook nunca bloquea la sesión y no deja el repositorio a medio rebase:

- si hay cambios sin commitear, un rebase en curso o la rama no tiene remoto, no hace el pull;
- si el rebase tiene conflictos o el remoto no responde, lo aborta y la rama queda como estaba;
- informa el resultado al usuario y al agente.

Si el hook avisa que no pudo sincronizar, el agente lo menciona al usuario al empezar y **no hace push** hasta que la rama esté al día con el remoto. El script solo depende de git y bash; si se modifica, debe seguir sin depender de `jq` ni de Python (ver `entorno.md`). Funciona con cualquier directorio de trabajo dentro del repositorio, porque Codex ejecuta el hook en el directorio de la sesión.
