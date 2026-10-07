# Regla: entregables y formato de salida

## Entregables

**Al analizar o redactar un caso, siempre se generan los `.md`.** Por cada acta se entregan como mínimo, dentro de su carpeta de acta (ver `organizacion-casos.md`):

- `descargo.md`: el escrito listo para presentar.
- `analisis.md`: uso interno, no se presenta. Contiene:
  - la tabla del análisis previo y los vicios detectados, ordenados;
  - los argumentos descartados por la verificación normativa y el motivo;
  - las notas para el presentante, en un máximo de 10 viñetas: qué datos faltan completar, el plazo para presentar, qué documentación conviene adjuntar y los riesgos de algún argumento;
  - la tabla "Fuentes normativas verificadas".

## Enlaces y referencias

- Los enlaces deben apuntar al pasaje citado: usar primero `#<nombre-de-seccion>` con el `id` o ancla real del destino, verificado en la página. No deducir ni inventar el fragmento solo a partir del título.
- Si el destino no tiene un `id` o ancla para ese pasaje, usar `#:~:text=<texto-referenciado>` con texto literal verificado y suficientemente específico. Codificar el texto para una URL; conservar la URL base del documento externo antes del fragmento. Para enlaces dentro del mismo documento, basta el fragmento.
- Si hay varias referencias a textos, se pueden usar índices correlativos en superíndice (`<sup>1</sup>`, `<sup>2</sup>`, etc.) junto al pasaje correspondiente, vinculados a sus fuentes. Cada índice debe permitir identificar sin ambigüedad el texto y su enlace; en Markdown con HTML, usar `<sup>[1](<URL-con-fragmento>)</sup>`.
- Aplicar esta precisión también a los enlaces de las tablas y anexos, conservando la URL completa visible cuando las reglas del escrito la exijan. Si no se puede verificar un destino preciso, informar la limitación sin fabricar un ancla ni un texto.

## PDF

- No se generan PDF ni otros formatos por iniciativa propia.
- **El PDF solo se ofrece cuando el usuario confirma que todo está bien.** Por ejemplo: "está todo ok", "quedó bien", "aprobado". En ese momento, y no antes, el agente pregunta con la **herramienta de preguntas** (`AskUserQuestion` en Claude Code, `request_user_input` en Codex; ver `AGENTS.md`) si quiere generar el PDF de los `.md` del caso. Las opciones son, por ejemplo:
  - solo el descargo;
  - el descargo y el análisis;
  - no generar PDF.

  El PDF se genera solo según lo que el usuario responda ahí, con la skill `generar-pdf`.
- Mientras el usuario pida cambios o no haya confirmado, no se pregunta por el PDF ni se lo genera.
- Si el usuario pide el PDF directamente, se genera sin preguntar.
- Si se modifica un `.md` que ya tenía PDF, el PDF queda desactualizado: se avisa al usuario y se vuelve a preguntar con la herramienta de preguntas cuando confirme los cambios.

## Archivo de casos resueltos

Si el encargo es únicamente organizar documentación existente de casos resueltos, se conservan los archivos originales sin crear `analisis.md`, redactar descargos ni convertir formatos. Se aplica la organización y verificación de integridad de `organizacion-casos.md`.
