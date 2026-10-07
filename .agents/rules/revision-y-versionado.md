# Regla: commit y push automáticos

## Autorización permanente

El usuario otorga autorización completa y permanente para hacer **commit y push de los cambios solicitados en este proyecto**, al repositorio configurado `git@github.com:consultoriojuridicoo/Redaccion-de-actas.git`. Esta autorización se aplica en Claude Code y Codex, a los turnos actuales y futuros, hasta que el usuario la revoque o limite. Incluye cambios pequeños, organización de archivos, escritos, análisis, reglas, skills, scripts y `AGENTS.md`.

- **Al terminar un encargo no se pregunta al usuario si los cambios están bien, si los revisó ni si quiere versionarlos.** Se informa lo que se hizo y se hacen commit y push directamente, sin esperar otra respuesta.
- No pedir autorización para hacer commit ni push: ni con la herramienta de preguntas, ni en texto, ni como requisito de revisión previa del usuario.
- La revisión del usuario no es una condición para versionar. Si después pide ajustes, se resuelven y se versiona el resultado. Si pide expresamente dejar los cambios locales, hacer solo commit o no publicar, se respeta esa indicación para ese encargo.
- No incluir cambios ajenos al encargo ni publicar credenciales. Respetar los archivos excluidos por `.gitignore` y el remoto autorizado.
- Esta autorización no elimina restricciones de las herramientas ni habilita eludir un bloqueo automático, como el hook que bloquea el commit si fallan las verificaciones. Si una operación queda bloqueada, informar la acción, el motivo y el estado del trabajo, sin simular que se completó.

## Verificaciones y ejecución

1. Completar los cambios y comprobar su resultado.
2. Ejecutar `python .agents/scripts/verificar_rutas.py`, `python .agents/scripts/verificar_paridad.py` y `python .agents/scripts/verificar_escritos.py`, y, si se modificó un script, los tests con `python -m unittest discover -s .agents/tests`. Si algo falla, corregir antes del commit. Los hooks de commit de Claude Code y Codex bloquean el `git commit` si alguna verificación falla (ver `AGENTS.md`).
3. Si se modificó código (scripts `.py`, `.ps1` o `.sh`), revisar y simplificar el código cambiado. No hace falta para documentos ni tests.
4. Revisar el diff y preparar únicamente los cambios del encargo. Crear un commit con mensaje en español: título en imperativo y descripción del motivo, detalles relevantes e impacto.
5. Sincronizar la rama con el remoto antes del push, resolviendo los conflictos. No subir una rama que siga desactualizada ni un merge a medio resolver. Si la sincronización trajo commits nuevos (con o sin conflictos), volver a ejecutar las verificaciones del paso 2 sobre el resultado antes del push; si alguna falla, corregirla y commitear la corrección antes de subir. Si un commit remoto contradice una instrucción del usuario más reciente, prevalece la más reciente y se informa la contradicción.
6. Hacer push a la rama correspondiente del remoto autorizado. Nunca hacer `push --force`. Si el push falla, informar el error y no reintentar con otra clave, otro destino ni otra configuración.
7. Verificar el resultado y comunicar el identificador del commit, la rama y si el push quedó completo o pendiente.

Si no hubo cambios, no crear un commit vacío. Las preguntas exigidas por otras reglas (por ejemplo, para datos faltantes de un caso o para generar un PDF) conservan su alcance, pero nunca se usan para pedir permiso de commit o push.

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

Si el hook avisa que no pudo sincronizar, el agente lo menciona al usuario y **no hace push** hasta que la rama esté al día con el remoto (paso 5). El script solo depende de git y bash; si se modifica, debe seguir sin depender de `jq` ni de Python (ver `entorno.md`). Funciona con cualquier directorio de trabajo dentro del repositorio, porque Codex ejecuta el hook en el directorio de la sesión.
