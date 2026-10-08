# Registro de decisiones del usuario

Historial de las instrucciones generales del usuario que fijaron o cambiaron una regla, con la fecha, el commit y el archivo donde quedaron. Sirve para que una sesión (de Claude Code o de Codex) no revierta lo que otra acordó con el usuario.

**Cómo se usa:**

- Al incorporar una instrucción general (ver **Mantenimiento de las instrucciones** en `AGENTS.md`), agregar una fila al final: fecha, decisión resumida, archivo donde quedó y commit. Si reemplaza una decisión anterior, indicarlo en la columna "Reemplaza" y no borrar la fila vieja.
- Antes de cambiar o eliminar una regla, buscarla en este registro. Si una instrucción del usuario más reciente la fijó, no se revierte sin una instrucción nueva del usuario. Ante una contradicción entre sesiones o con un commit remoto, prevalece la instrucción más reciente del usuario y se informa la contradicción (ver `revision-y-versionado.md`).
- Se registran solo decisiones generales. Los datos de un caso concreto no van acá.

| Fecha | Decisión | Dónde quedó | Commit | Reemplaza |
|---|---|---|---|---|
| 07/10/2026 | Toda norma y artículo citado se verifica en un sitio oficial y se enlaza. | `rules/verificacion-normativa.md` | 1c1b479 | — |
| 07/10/2026 | La salida es siempre `.md`. El PDF se genera solo si el usuario lo pide o confirma por su cuenta que el escrito está bien. | `rules/formato-salida.md` | a60e4f4 | Salida siempre en PDF |
| 07/10/2026 | El encabezado del descargo nunca lleva domicilio procesal ni electrónico ni patrocinio letrado, aunque digan `[COMPLETAR]`. | `rules/redaccion-escrito.md` | 0108a0d | — |
| 07/10/2026 | Fórmula del encabezado: "en la causa de referencia a acta de infracción número <N° de acta>". | `rules/redaccion-escrito.md` | 0108a0d | — |
| 07/10/2026 | Toda instrucción aplicable a cualquier acta se incorpora a las instrucciones del proyecto en el mismo turno. | `AGENTS.md` (Mantenimiento) | d7f2dd6 | — |
| 07/10/2026 | No asumir nada instalado; autorización completa para instalar Python, pip y paquetes. | `rules/entorno.md` | b67b4c1 | — |
| 07/10/2026 | Instrucciones organizadas en `AGENTS.md` (índice), `.agents/rules/` y `.agents/skills/`. | `AGENTS.md` | e949c32 | Prompt base en bloque aparte |
| 07/10/2026 | Casos en `juzgados/<juzgado>/<persona>/<acta>/` con rutas cortas (≤100 caracteres), sin depender de `core.longpaths`. | `rules/organizacion-casos.md` | 953d23c | — |
| 07/10/2026 | Todo lo que funciona en Claude Code debe funcionar en Codex, y viceversa. | `AGENTS.md` (Compatibilidad) | bf3300a | — |
| 07/10/2026 | Los fragmentos `#:~:text=` de los enlaces llevan solo el encabezado o nombre del artículo, regla o ley, no el texto citado. | `rules/formato-salida.md` | 67b0f79 | Fragmento con el texto citado |
| 07/10/2026 | Cierre del escrito: "A la espera de una resolución favorable a lo solicitado." y "Saluda a Ud. Atentamente", sin "SERÁ JUSTICIA", firma ni bloque de DNI. | `rules/redaccion-escrito.md` | 8e99c2f | — |
| 07/10/2026 | El descargo no lleva anexo de enlaces; la tabla de fuentes queda solo en `analisis.md`. | `rules/redaccion-escrito.md` | 626257b | Anexo de normativa citada |
| 07/10/2026 | Commit y push automáticos al terminar cada encargo; no se pregunta si los cambios están bien ni se pide permiso para versionar. | `rules/revision-y-versionado.md` | 63e3d83, cf856eb | Revisión y confirmación previas (c0c06d9, f949ea9) |
| 07/10/2026 | Sincronizar con el remoto también en cada mensaje, no solo al abrir la conversación, con el fetch en segundo plano. | `rules/revision-y-versionado.md` | — | Pull solo al iniciar (4cbce37) |
| 07/10/2026 | Cada caso registra estado y vencimientos al comienzo de `analisis.md`; `estado_casos.py` los lista por urgencia. | `rules/organizacion-casos.md` | — | — |
| 07/10/2026 | Los materiales de `.agents/materiales/` se nombran según su contenido, sin nombres originales ni datos personales; la documentación de varias actas va junto a un acta de referencia y no en `.agents/archivo/`. | `rules/organizacion-casos.md` | — | Nombres originales acortados; `.agents/archivo/documentacion-comun/` |
| 07/10/2026 | En Codex no se usa la herramienta de preguntas (se omite sola tras un timeout): la pregunta se escribe en el chat y el turno termina hasta la respuesta. | `AGENTS.md` (Herramienta de preguntas), `.codex/config.toml` | — | `request_user_input` / `request_user_input_async` en Codex |
| 07/10/2026 | En Codex, la pregunta en texto es una sola oración concisa con las alternativas dentro de ella, sin lista numerada (las instrucciones internas de Codex prohíben preguntas de opción múltiple en texto). | `AGENTS.md` (Herramienta de preguntas) | — | Preguntas en texto con opciones numeradas |
| 07/10/2026 | En Claude Code, una pregunta obligatoria que vuelve sin respuesta (timeout o diálogo cancelado) se repite en texto y el turno termina hasta la respuesta; la configuración de usuario fija `askUserQuestionTimeout` y `dialogExpiry` en `never`. | `AGENTS.md` (Herramienta de preguntas) | — | — |
| 08/10/2026 | Los descargos se redactan en primera persona del presentante, incluido el encabezado, relato, solicitudes, reservas y cierre «Saludo a Ud. Atentamente»; se conservan las citas literales y referencias a terceros. | rules/redaccion-escrito.md; skills/redactar-descargo/SKILL.md y plantilla; scripts/verificar_escritos.py | Commit que incorpora esta fila | Redacción en tercera persona y cierre «Saluda a Ud. Atentamente» (8e99c2f) |
| 08/10/2026 | Todos los descargos actuales y futuros contienen «SEÑOR JUEZ ADMINISTRATIVO DE INFRACCIONES DE TRÁNSITO», «PROVINCIA DE BUENOS AIRES – JURISDICCIÓN <jurisdicción correspondiente>», **S/D** y la presentación «Por la presente, yo,»; se conserva la identificación del juzgado real de radicación. | rules/redaccion-escrito.md; skills/redactar-descargo/SKILL.md y plantilla; scripts/verificar_escritos.py | Commit que incorpora esta fila | Fórmula anterior «Señor/a Juez/a del…» e inicio directo con el nombre |
| 08/10/2026 | Se permite omitir el título del descargo y el bloque duplicado de causa, acta y dominio cuando lo pide el usuario; permanecen la fórmula de destinatario, el juzgado real y el número de acta en la presentación. Se aplicó a los escritos de Karina y Diego. | rules/redaccion-escrito.md; skills/redactar-descargo y plantilla; scripts/verificar_escritos.py | Commit que incorpora esta fila | Exigencia automática de título y bloque separado de identificación |
| 08/10/2026 | Priorizar nulidad y defensas para dejar sin efecto la imputación; pasar al 50 % solo tras evaluación fundada de inviabilidad, comprobando condiciones antes de presentar. No solicitar el descuento automáticamente ni garantizar su disponibilidad posterior. | rules/redaccion-escrito.md; skills/redactar-descargo/SKILL.md | Commit que incorpora esta fila | Pedido del 50 % como subsidiario automático; petición agregada a Diego en 6e1b68d |
