# Regla: entregables y formato de salida

## Entregables

**Siempre se generan los `.md`.** Por cada acta se entregan como mínimo, dentro de su carpeta de acta (ver `organizacion-casos.md`):

- `Descargo_<N° de acta>.md`: el escrito listo para presentar.
- `Analisis_y_notas_<N° de acta>.md`: uso interno, no se presenta. Contiene:
  - la tabla del análisis previo y los vicios detectados, ordenados;
  - los argumentos descartados por la verificación normativa y el motivo;
  - las notas para el presentante, en un máximo de 10 viñetas: qué datos faltan completar, el plazo para presentar, qué documentación conviene adjuntar y los riesgos de algún argumento;
  - la tabla "Fuentes normativas verificadas".

## PDF

- No se generan PDF ni otros formatos por iniciativa propia.
- **El PDF solo se ofrece cuando el usuario confirma que todo está bien.** Por ejemplo: "está todo ok", "quedó bien", "aprobado". En ese momento, y no antes, el agente pregunta con la herramienta **`AskUserQuestion`** si quiere generar el PDF de los `.md` del caso. Las opciones son, por ejemplo:
  - solo el descargo;
  - el descargo y el análisis;
  - no generar PDF.

  El PDF se genera solo según lo que el usuario responda ahí, con la skill `generar-pdf`.
- Mientras el usuario pida cambios o no haya confirmado, no se pregunta por el PDF ni se lo genera.
- Si el usuario pide el PDF directamente, se genera sin preguntar.
- Si se modifica un `.md` que ya tenía PDF, el PDF queda desactualizado: se avisa al usuario y se vuelve a preguntar con `AskUserQuestion` cuando confirme los cambios.
