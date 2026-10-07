# Regla: organización de los casos (juzgado, persona y acta)

Cada caso (documentos de entrada y entregables) se guarda dentro de la carpeta `juzgados/`, en tres niveles: juzgado, persona afectada y acta.

```
juzgados/<juzgado>/<persona-afectada>/acta-<N° de acta>/
├── <acta y notificación originales>.pdf
├── Descargo_<N° de acta>.md
└── Analisis_y_notas_<N° de acta>.md
```

- **Carpeta raíz de casos: `juzgados/`.** Todas las carpetas de juzgado van adentro de ella.
- **Nivel de juzgado.** Es el juzgado donde radica la causa según la notificación. Por ejemplo, "Juzgado de Faltas Municipal N° 3" de Avellaneda corresponde a `juzgados/juzgado-faltas-municipal-3-avellaneda/`.
- **Nivel de persona afectada.** Es la persona a quien se le imputa el acta. Por ejemplo, "Hernán Mauricio Anriquez" corresponde a `juzgados/juzgado-faltas-municipal-3-avellaneda/hernan-mauricio-anriquez/`.
- **Nivel de acta.** Hay una carpeta por cada acta, con el prefijo `acta-` seguido del número de acta completo, con dígito verificador. Por ejemplo, el acta 123-123-000489024-3 corresponde a `.../hernan-mauricio-anriquez/acta-123-123-000489024-3/`. Esa carpeta es el expediente del caso y reúne todo lo que se vaya sumando:
  - documentos de entrada: acta, notificación, sobre o acuse;
  - entregables: descargo, análisis y notas, y PDF si se generó;
  - actuaciones posteriores: constancia de presentación con cargo, resolución del juzgado, recursos;
  - prueba aportada: fotos, constancias.
- **Documentos de entrada:** cuando el usuario deja un acta o una notificación en la raíz del proyecto, el agente la mueve a la carpeta del acta correspondiente, conservando el nombre original del archivo.
- **Formato de los nombres de carpeta:** minúsculas, palabras separadas con guiones, sin tildes ni eñes (`ñ` pasa a `n`), sin símbolos como `°` o `N°`, y sin palabras de relleno ("de", "del", "la"). Para los juzgados, siempre se incluye el número y el partido o la localidad.
- **Reutilizar carpetas existentes:** antes de crear una carpeta, revisar si ya existe una para ese juzgado, esa persona o esa acta, y usarla. No crear variantes del mismo nombre.
- **Qué queda en la raíz del proyecto:** solo `AGENTS.md`, `.gitignore`, `.agents/`, `.claude/`, `juzgados/` y el entorno virtual `.venv/` (excluido de git). Ningún documento de un caso queda fuera de su carpeta de acta.
