# Regla: entregables y formato de salida

## Entregables

**Al analizar o redactar un caso, siempre se generan los `.md`.** Por cada acta se entregan como mínimo, dentro de su carpeta de acta (ver `organizacion-casos.md`):

- `descargo.md`: el escrito listo para presentar.
- `analisis.md`: uso interno, no se presenta. Contiene:
  - la tabla del análisis previo y los vicios detectados, ordenados;
  - los argumentos descartados por la verificación normativa y el motivo;
  - las notas para el presentante, en un máximo de 10 viñetas: qué datos faltan completar, el plazo para presentar, qué documentación conviene adjuntar y los riesgos de algún argumento;
  - la tabla "Fuentes normativas verificadas".

El descargo en Markdown y PDF no lleva anexo de normativa ni una página o listado final de enlaces. Se conservan los hipervínculos en el cuerpo; la tabla de fuentes queda en el análisis interno.

## Enlaces y referencias

- **Presentación de los enlaces en PDF y Word:** cuando el usuario solicite el descargo en PDF o Word (`.docx`), las referencias a artículos, leyes, decretos, resoluciones y demás fuentes oficiales se muestran en negro y sin subrayado, con la tipografía del texto circundante. Se conservan los hipervínculos activos y sus destinos oficiales: solo cambia su apariencia. En Word, aplicar este formato tanto a los enlaces sin visitar como a los visitados. Comprobar al exportar que los enlaces sigan funcionando y no aparezcan azules ni subrayados. El Markdown original conserva sus enlaces; esta regla visual se aplica únicamente a las exportaciones solicitadas y no autoriza a generarlas por iniciativa propia.
- Los enlaces deben apuntar al pasaje citado: usar primero `#<nombre-de-seccion>` con el `id` o ancla real del destino, verificado en la página. No deducir ni inventar el fragmento solo a partir del título.
- Si el destino no tiene un `id` o ancla para ese pasaje, usar `#:~:text=<encabezado>` solo con el **nombre que identifica el pasaje**, no con el texto citado: por ejemplo, el encabezado del artículo (`ARTÍCULO 28`, `ARTICULO 44`), el número de inciso, el título de una regla o el nombre de una ley. El fragmento solo sirve para que el usuario ubique ese lugar dentro del documento; el contenido citado va en el escrito, no en la URL.
  - Copiar el encabezado tal como figura en la fuente verificada (mayúsculas, tildes, puntuación) y codificarlo para URL. En los fragmentos de texto, `-`, `,` y `&` son delimitadores: se codifican como `%2D`, `%2C` y `%26`. Por ejemplo, el art. 28 de la Ley 13.927 (encabezado `ARTÍCULO 28.-`): `https://normas.gba.gob.ar/documentos/62v1DFL6.html#:~:text=ART%C3%8DCULO%2028.`.
  - El fragmento debe identificar un único lugar. Si el encabezado aparece varias veces en el documento (por ejemplo, el "art. 22" del Decreto 532/09 está en el texto principal y en los anexos), extenderlo solo con la parte del **propio encabezado** que lo distingue, como el sufijo (`ARTÍCULO 28 Bis`) o la referencia que trae el encabezado (`ARTÍCULO 22 (refiere al artículo 44`). No agregar frases del cuerpo del artículo ni usar rangos (`texto1,texto2`), que resaltan todo lo que hay entre los dos textos.
  - Conservar la URL base del documento externo antes del fragmento. Para enlaces dentro del mismo documento, basta el fragmento.
- Si hay varias referencias a textos, se pueden usar índices correlativos en superíndice (`<sup>1</sup>`, `<sup>2</sup>`, etc.) junto al pasaje correspondiente, vinculados a sus fuentes. Cada índice debe permitir identificar sin ambigüedad el texto y su enlace; en Markdown con HTML, usar `<sup>[1](<URL-con-fragmento>)</sup>`.
- Aplicar esta precisión también a las tablas de fuentes del análisis interno, donde se conserva la URL completa visible. No agregar esas tablas ni un anexo de enlaces al descargo. Si no se puede verificar un destino preciso, informar la limitación sin fabricar un ancla ni un texto.

## PDF

- No se generan PDF ni otros formatos por iniciativa propia.
- En los PDF, los títulos y subtítulos se alinean a la izquierda, sin justificación. Esta regla no cambia la alineación del cuerpo del escrito.
- **El PDF solo se ofrece cuando el usuario confirma que todo está bien.** Por ejemplo: "está todo ok", "quedó bien", "aprobado". En ese momento, y no antes, el agente pregunta con la **herramienta de preguntas** (`AskUserQuestion` en Claude Code; en Codex, la pregunta en texto y cortar el turno hasta la respuesta; ver `AGENTS.md`) si quiere generar el PDF de los `.md` del caso. Las opciones son, por ejemplo:
  - solo el descargo;
  - el descargo y el análisis;
  - no generar PDF.

  El PDF se genera solo según lo que el usuario responda ahí, con la skill `generar-pdf`.
- Mientras el usuario pida cambios o no haya confirmado, no se pregunta por el PDF ni se lo genera. Tampoco se le pregunta si el escrito está bien para provocar esa confirmación: se espera a que el usuario lo diga.
- Si el usuario pide el PDF directamente, se genera sin preguntar.
- Si se modifica un `.md` que ya tenía PDF, el PDF queda desactualizado: se avisa al usuario y se vuelve a preguntar con la herramienta de preguntas cuando confirme los cambios.

## Archivo de casos resueltos

Si el encargo es únicamente organizar documentación existente de casos resueltos, se conservan los archivos originales sin crear `analisis.md`, redactar descargos ni convertir formatos. Se aplica la organización y verificación de integridad de `organizacion-casos.md`.

## Estado de entrega

Un borrador puede conservar advertencias. Antes de llamarlo listo, completar la segunda lectura y ejecutar el control de entrega sobre ese escrito. La revisión, la aprobación del texto y su presentación son hechos distintos. Si se solicita directamente un archivo con pendientes críticos, rotularlo como borrador, indicar los pendientes y preservar el último aprobado.

Para Word y ZIP, esperar un pedido explícito del formato. Mantener los derivados en el expediente y fuera de Git. Si el interesado solicita un paquete, cotejar la lista de adjuntos individuales con los originales y registrar en la revisión `adjuntos_individuales` con los nombres autorizados, nunca archivos compartidos entre personas. Ejecutar `asistente.py paquete <juzgado/persona/acta> <escrito-exportado> <adjuntos...>` para verificar la selección previa y agregar `--confirmado` al generar exactamente lo autorizado. Excluir borradores, controles internos y el análisis.

Antes de exportar un lote solicitado, usar `asistente.py estado-entrega <juzgado/persona/acta> ...` con el intérprete de la instalación. Informar el resultado y los motivos por acta, distinguiendo los encargos de solo análisis. No inferir la aprobación del cliente de la aptitud técnica. Generar únicamente los formatos y documentos pedidos.
