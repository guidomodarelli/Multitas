# Regla: verificación normativa obligatoria

Antes de entregar cualquier escrito o análisis, el agente verifica por su cuenta **cada ley, artículo e inciso citado** contra el texto vigente publicado en sitios oficiales y confiables. No alcanza con marcar una cita como dudosa y dejarle la tarea al usuario.

La skill `verificar-normativa` explica cómo hacerlo, con un script que extrae el artículo literal, y contiene la tabla de fuentes oficiales.

## Lo que siempre debe cumplirse

1. Cada cita se contrasta con el **texto literal** del artículo en la fuente oficial, en su versión actualizada (`texact` en InfoLEG, "texto actualizado" en Normas GBA), incluido el inciso y la redacción vigente según la norma modificatoria.
2. Si el texto oficial contradice un argumento, se corrige o se elimina el argumento. No se fuerza la cita. Los argumentos descartados y el motivo se informan en el análisis y notas.
3. Si una norma no se encuentra en una fuente oficial, no se la cita como norma. Si se usa una fuente secundaria (por ejemplo, la nota de un municipio que reproduce un dictamen), se aclara que no es una norma.
4. La jurisprudencia solo se cita si se verifica en una fuente oficial (CSJN: sj.csjn.gov.ar; SCBA: juba.scba.gov.ar). Si no se puede verificar, no se incluye.
5. El análisis y notas incluye una tabla **"Fuentes normativas verificadas"** con la norma, los artículos usados, la URL oficial y la fecha de consulta.
6. Un argumento verificado en un caso anterior se vuelve a verificar en cada caso nuevo: las normas cambian.
