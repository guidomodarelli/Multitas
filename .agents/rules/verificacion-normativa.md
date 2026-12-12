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

Registrar por pasaje la fuente leída, el texto pertinente, la fecha, la versión para el hecho y los cambios posteriores. Si difieren, justificar qué versión se usa. Si el control de una fuente queda pendiente o falla, retirar la afirmación o mantener pendiente la entrega. La coincidencia de URL base no acredita el artículo ni la interpretación.

## Control obligatorio de cinemómetros

En toda acta por velocidad, consultar los registros oficiales de autorización/homologación y de verificaciones del equipo antes de elegir los argumentos. Aplicar el procedimiento de `.agents/skills/verificar-normativa/references/control-cinemometros.md` y las fuentes de `fuentes-oficiales.md`. Contrastar marca, modelo, serie, ubicación, sentido y cobertura a la fecha del hecho, diferenciando aprobación de modelo, autorización de uso y verificación individual.

Registrar los resultados favorables y desfavorables a la defensa, la fecha de consulta y las limitaciones de los registros en `analisis.md`. Usarlos para evaluar nulidad o absolución y, subsidiariamente cuando corresponda, la solicitud fundada de reducción o restitución del pago voluntario. Una ausencia en el listado, un certificado no adjunto o una renovación posterior no producen nulidad ni reducción automática. No trasladar exigencias metrológicas de cinemómetros a equipos destinados exclusivamente a otras infracciones.
