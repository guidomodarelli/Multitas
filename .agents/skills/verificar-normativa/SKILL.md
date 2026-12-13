---
name: verificar-normativa
description: Verifica en fuentes oficiales (InfoLEG, Normas GBA) el texto literal de cada ley, artículo e inciso que se cita en un descargo o análisis de infracción de tránsito, y arma la tabla de fuentes verificadas. Usar siempre antes de citar una norma, al revisar citas de un escrito existente, al identificar en el nomenclador (Anexo V del Decreto 532/09) la infracción que imputa un acta, o cuando el usuario pregunte qué dice un artículo.
---

# Verificar normativa

Antes de aplicar criterios locales, resolver la competencia de **cada** acta según `.agents/rules/alcance.md`. Los criterios bonaerenses de esta guía requieren cobertura de `ar-b`. Para la Ciudad Autónoma de Buenos Aires (`ar-c`), reemplazar esas guías por `territorios/ar-c/reglas.md`, `plantilla-descargo.md`, `argumentos.md` y `fuentes.md`: destinatario Controlador Administrativo de Faltas, domicilio legal en la Ciudad y dirección electrónica (Ley 1217, art. 16), estructura I a V. Nunca mezclar fórmulas, normas o calendarios de las dos jurisdicciones.

Aplica la regla `.agents/rules/verificacion-normativa.md`. Los comandos se ejecutan desde la raíz del proyecto.

## Pasos

1. **Ubicar la fuente oficial** de la norma en `.agents/skills/verificar-normativa/references/fuentes-oficiales.md`. Si no está:
   - buscarla solo en InfoLEG (`servicios.infoleg.gob.ar`, `argentina.gob.ar/normativa`) o en Normas GBA (`normas.gba.gob.ar`);
   - preferir la versión de texto actualizado (`texact` en InfoLEG);
   - si se encuentra y es de uso frecuente, agregarla a ese archivo.
2. **Extraer el artículo literal** con el script. Usa solo la biblioteca estándar, así que funciona con cualquier Python 3.10 o superior, sin `.venv`:
   ```bash
   python .agents/skills/verificar-normativa/scripts/extraer_articulo.py <url-oficial> <articulo>
   python .agents/skills/verificar-normativa/scripts/extraer_articulo.py https://normas.gba.gob.ar/documentos/62v1DFL6.html "28 bis"
   ```
   - El script muestra **todas** las apariciones de ese número de artículo, cada una con el contexto previo, porque una misma norma puede repetir la numeración. Por ejemplo, el Decreto 532/09 tiene varios "art. 22" (texto principal, anexos, nomenclador); el del nomenclador se reconoce porque dice "(refiere al artículo 44 de la Ley Nacional…)".
   - Solo reconoce encabezados reales de artículo, no referencias cruzadas como "artículo 22 de la Ley…".
   - Para artículos largos, usar `--max-caracteres` con un valor alto.
   - Si devuelve "No se encontró", probar el número con otro formato ("28 bis", "35") y revisar la URL antes de concluir que el artículo no existe.
3. **Comparar** lo que dice el texto con lo que el escrito le atribuye: inciso, alcance, excepciones y plazos. Prestar atención a las excepciones que restringen el argumento. Por ejemplo, el art. 28 de la Ley 13.927 exceptúa a los "cinemómetros fijos automáticos" de la notificación a menos de 10 km.
4. **Decidir:**
   - si el texto respalda el argumento, se cita con su link oficial en la primera mención;
   - si lo contradice o no lo respalda, se corrige o se elimina el argumento y se registra en "Argumentos descartados" del análisis, con el motivo;
   - si la fuente es secundaria (nota de prensa, sitio municipal), se aclara que no es una norma.
5. **Registrar** cada norma usada en la tabla "Fuentes normativas verificadas" del análisis: norma, artículos usados, URL oficial y fecha de consulta (la que imprime el script). Este registro queda en el análisis interno. El escrito conserva las citas con hipervínculos en el cuerpo, sin anexo de normativa ni página de enlaces.

## Registros técnicos de cinemómetros

Para actas por velocidad, aplicar también `references/senalizacion.md`: determinar la máxima legal de referencia y el supuesto de señalización, buscar evidencia histórica y medir la anticipación cuando sea posible, documentando las limitaciones.

Para toda acta por velocidad, además de verificar las normas, ejecutar el control de registros oficiales de `references/control-cinemometros.md`. Las fuentes y el modo de contrastar las vigencias forman parte de la investigación previa a la estrategia; los resultados se registran en el análisis y se trasladan al descargo solo con el alcance que efectivamente acreditan.

## Jurisprudencia

Solo se cita si se verifica en una fuente oficial: CSJN en `sj.csjn.gov.ar` y SCBA en `juba.scba.gov.ar`. Si no se puede verificar, no se incluye.

## Errores frecuentes

- **Confiar en un catálogo o en un caso anterior.** El texto puede haber cambiado: cada caso se verifica de nuevo.
- **Tomar el primer "art. N" que aparece** sin mirar el contexto, cuando la norma tiene anexos con su propia numeración.
- **Citar una norma por su número sin precisar el cuerpo normativo.** Por ejemplo, "art. 22" sin aclarar si es de la Ley 13.927 o del Anexo V del Decreto 532/09.

## Destino exacto y aplicabilidad

Usar `--pasaje 'ARTÍCULO 28.'` o `--pasaje '#id-real'` para exigir unicidad. Con `--inciso 'a)'` se acota la búsqueda. Con `--cita 'texto literal'` se compara la transcripción. Si hay varios destinos, no tomar el primero por defecto. Comparar también la versión pertinente a la fecha del hecho, los cambios posteriores y el texto actual. Justificar expresamente la aplicación temporal y registrar en el análisis el pasaje realmente leído. Ante un enlace retirado volver a la ficha oficial de la norma y localizar el texto actualizado. Los controles locales no sustituyen la verificación en línea del caso.
