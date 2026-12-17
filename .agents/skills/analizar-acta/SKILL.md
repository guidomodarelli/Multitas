---
name: analizar-acta
description: Analiza un acta de infracción de tránsito de la Provincia de Buenos Aires (PDF de acta y notificación) antes de redactar el descargo. Extrae texto, metadatos e imágenes, amplía fotos y campos del formulario, arma la tabla de datos con [FALTA], ordena los vicios, crea la carpeta del caso y escribe analisis.md. Usar siempre que el usuario aporte un acta o notificación nueva, pida analizarla o pregunte qué vicios tiene.
---

# Analizar acta

Antes de aplicar criterios locales, resolver la competencia de **cada** acta según `.agents/rules/alcance.md`. Los criterios bonaerenses de esta guía requieren cobertura de `ar-b`. Para un acta de la Ciudad Autónoma de Buenos Aires, aplicar `territorios/ar-c/` (reglas, plantilla, argumentos, plazos y fuentes) y no los recursos bonaerenses. Completar `autoridad_acta`, `autoridad_notificacion` y `sede` en el bloque inicial.

Paso previo a `redactar-descargo`. Los comandos se ejecutan desde la raíz del proyecto. Antes de empezar, leer y aplicar:
- `.agents/rules/organizacion-casos.md`
- `.agents/rules/entorno.md`
- `.agents/rules/verificacion-normativa.md`
- `.agents/rules/formato-salida.md`

## Pasos

1. **Preparar el entorno** con el script de instalación (ver `entorno.md`). El script de extracción necesita PyMuPDF.

2. **Extraer el contenido del acta:**
   ```bash
   <python de .venv> .agents/skills/analizar-acta/scripts/extraer_acta.py extraer "<ruta del acta>.pdf"
   ```
   El comando imprime el directorio temporal de salida. Leer cada archivo por su ruta completa con el lector del agente desde la raíz del programa. Evitar cambiar de directorio o encadenar órdenes de terminal para abrirlos. Revisar todos los resultados.
   - `texto.txt`: los campos del formulario y el texto de la notificación;
   - `metadatos.json`: el generador y la fecha de creación del PDF. Sirven para contrastar la fecha de creación con la fecha de emisión que declara el acta;
   - `pagina-N.png`: la página completa. Hay que verla, porque los campos vacíos del formulario no aparecen en el texto;
   - `imagen-P-I.png`: las fotos de la infracción, la patente y las firmas.

3. **Ampliar lo que no se lee bien** con coordenadas en píxeles de la imagen original:
   ```bash
   <python de .venv> .agents/skills/analizar-acta/scripts/extraer_acta.py ampliar <imagen.png> X0 Y0 X1 Y1 --escala 2
   ```
   Usarlo para leyendas sobreimpresas (fecha, hora, tiempos de luz roja y amarilla, velocidad), contadores de semáforo, patentes y la ubicación del vehículo respecto de la línea de detención.

   **Cerrar la lectura antes de responder o de mover el original.** Conservar los datos y las referencias de las páginas necesarias para el análisis. Al terminar la inspección y las ampliaciones, incluso si queda una duda que obliga a detener el trámite, ejecutar el cierre con la ruta exacta que imprimió el extractor.

   ```bash
   <python> -B .agents/skills/analizar-acta/scripts/extraer_acta.py finalizar "<directorio-temporal>"
   ```

   Verificar el resultado. Si una lectura ya publicada se interrumpe, finalizarla al retomar. Un error o una cancelación durante la extracción descarta el trabajo parcial. Si el inventario detecta un agregado, una modificación o un enlace, investigar el motivo y conservar los archivos. No borrar a mano la carpeta ni aplicar el cierre a salidas elegidas con `--salida`. Guardar las ampliaciones que deban persistir fuera de la carpeta temporal.

4. **Consultar los datos faltantes y crear la carpeta del caso.** Revisar lo extraído del acta y la notificación junto con lo que ya aportó el usuario. Si faltan datos relevantes para el caso (por ejemplo, identidad del presentante, DNI, domicilio real, autoridad de juzgamiento, número de acta o fecha de recepción), agrupar las dudas y consultarlas con `AskUserQuestion` en Claude Code; en Codex, escribirlas en el chat y terminar el turno hasta la respuesta, sin herramienta de preguntas (ver `AGENTS.md`). Esperar la respuesta para las tareas que dependan de esos datos. Si falta identificar juzgado, persona o acta, no crear la carpeta ni mover los originales: conservarlos en su ubicación de entrada y continuar solo con tareas independientes. No usar `juzgados/por-identificar/` ni `sin-titular` para casos nuevos; esa ubicación se reserva al archivo de casos ya resueltos. Con los datos de clasificación confirmados, crear o reutilizar la carpeta según `organizacion-casos.md` y mover allí los originales, conservando sus nombres.

   Aplicar la regla de contradicciones de `alcance.md`. Por ejemplo, si difieren los juzgados, preguntar «En la página 1 del acta figura <juzgado A> y en la página 2 del aviso figura <juzgado B>. Para saber a quién dirigir el escrito, ¿recibiste otra comunicación que indique dónde quedó radicada la causa?». Evitar pedirle que elija un juzgado. Si responde sin aportar un documento, distinguir su relato del texto original. Registrar solo la aclaración que efectivamente resolvió la duda y mantener pendientes las demás.

   Si falla una lectura técnica, comprobar el alcance del impedimento. El rechazo de un comando no implica que falte acceso al resto de las herramientas. No trasladar ese diagnóstico al cliente ni anticipar permisos para una operación futura.

   Para un PDF, JPEG o PNG de un único expediente dejado directamente en la raíz del programa, hacer el traslado con el intérprete de la instalación. Ejecutar cada comando por separado desde esa raíz.

   ```bash
   <python> -B .agents/scripts/asistente.py huella "<nombre-original>"
   <python> -B .agents/scripts/asistente.py incorporar "<nombre-original>" <sha256> "<juzgado>/<persona>/<acta>"
   ```

   Usar la huella de la versión examinada. El comando comprueba la copia y completa el traslado sin activar la bandeja. Si detecta una contradicción o una página dudosa, conservar el original, resolver lo que se pueda con la evidencia y aplicar el cotejo por página de la sección de lotes mediante `--cotejo`. Dejar constancia en el análisis. Si falla el último paso por permisos, reintentar el mismo comando una vez resuelto el impedimento. Evitar cualquier borrado separado. Para un adjunto externo conservar el archivo de origen y verificar la copia privada. Para documentos compartidos entre actas usar las asociaciones por página.

5. **Identificar la infracción en el nomenclador.** Con la skill `verificar-normativa`, buscar el artículo que cita el acta en el Anexo V del Decreto 532/09 (el que dice "refiere al artículo … de la Ley Nacional") y su norma sustantiva en la Ley 24.449. Anotar la escala de UF y la calificación de la falta (leve o grave).

   - Si el documento identifica el acta con código o modalidad **01**, tratarla como un acta labrada manualmente por personal policial y notificada en el momento de la constatación. Esa modalidad no identifica, por sí sola, la conducta imputada, el artículo, el inciso ni la escala de UF: determinarlos únicamente con los campos y la descripción del acta concreta.

6. **Armar la tabla de datos:**
   - número de acta y de causa, fecha, hora y lugar exacto de la constatación;
   - dominio, conductor y titular registral;
   - infracción imputada, norma citada en el acta y su correspondencia en el nomenclador y en la Ley 24.449;
   - datos de la medición según el tipo de infracción:
     - **velocidad:** velocidad registrada, límite de la vía, diferencia absoluta y porcentual;
     - **semáforo:** tiempos de luz roja y amarilla que informa el equipo, y lo que muestran las imágenes (contadores, posición del vehículo);
   - equipo usado: marca, modelo, número de serie, aprobación de modelo u homologación, autorización de uso y fecha de última verificación;
   - agente o autoridad que constata: nombre, cargo, legajo y firma;
   - fecha de emisión y fecha de notificación, y medio de notificación;
   - plazo y vía para presentar el descargo.

   Aplicar la [guía de cotejo de notificación, acta y prueba por cargo](references/cotejo-acta.md). Completar las tablas internas de notificaciones, nueve controles del acta, titularidad a la fecha del hecho, atribución fotográfica y congruencia por cargo. La misma plantilla sirve en Ciudad con los requisitos de su propio módulo. Resolver primero la atribución a la persona y al vehículo.

   Marcar con **[FALTA]** cada dato exigible que no figure en la pieza examinada. Registrar su relevancia y si puede cotejarse con otras constancias del expediente. Si un dato relevante no figura en los documentos y el usuario puede aportarlo, consultarlo según el paso 4 y registrar el origen de la respuesta. La información aportada no subsana ni borra las omisiones del acta. No inventar datos; usar `[COMPLETAR: …]` solo para datos que sigan pendientes después de la consulta.

   **En actas de velocidad, controlar siempre los registros oficiales del cinemómetro** con `.agents/skills/verificar-normativa/references/control-cinemometros.md`. Completar la tabla con las coincidencias y discrepancias de marca, modelo, serie, instalación y sentido, los certificados y sus vigencias al hecho. Incorporar resultados que respalden la regularidad del equipo y las limitaciones de cobertura histórica, además de posibles defectos; no convertir una fila ausente en inexistencia de verificación.

   **En actas de velocidad, revisar la máxima aplicable y la señalización** con `.agents/skills/verificar-normativa/references/senalizacion.md`. Buscar evidencia fechada y estimar la anticipación cuando haya datos suficientes; registrar también las limitaciones y la información insuficiente, sin presumir ausencia de cartel ni exigir 500 metros a todos los equipos.

7. **Calcular los plazos** con la skill `calcular-plazos` y la norma verificada (por ejemplo, el art. 35 inc. G del Decreto 532/09 y el art. 35 inc. g de la Ley 13.927). Comparar el cómputo con el documento. Distinguir despacho inicial, fecha fehaciente y emplazamiento. Si se alega Domicilio Vial Electrónico bonaerense, usar el modo DVE de esa skill y su fecha acreditada de perfeccionamiento. Si no consta la fecha necesaria, pedir al usuario la constancia concreta que pueda aclararla, según el paso 4. Si tras la consulta sigue sin conocerse, dejarla como `[COMPLETAR]` y no dar un vencimiento por confirmado. Verificar el calendario de la sede en ambos tramos. Ante hipótesis de pago y descargo bonaerenses de 30 y 15 días, aplicar la comparación conjunta de la skill `calcular-plazos` con la recepción y el cupón disponibles. Registrar las fechas y los vencimientos confirmados en el bloque de seguimiento del comienzo de `analisis.md` (ver `organizacion-casos.md`); lo que no se conoce queda vacío, con el motivo en `observaciones`.

8. **Listar los vicios** ordenados de más fuerte a más débil, cada uno con el dato concreto del acta que lo sustenta.

9. **Escribir el análisis** con `.agents/skills/analizar-acta/assets/plantilla-analisis.md` en la carpeta del acta: `analisis.md`. Completar el bloque de seguimiento del comienzo (estado, tipo de infracción, fechas y vencimientos). Después de crear la carpeta y los archivos, ejecutar `python .agents/scripts/verificar_rutas.py --datos` (ver `organizacion-casos.md`) y `python .agents/scripts/estado_casos.py` para confirmar que el caso aparece con su vencimiento o con el motivo por el que falta.

10. **Avisar al usuario de forma explícita** si el acta no coincide con lo que anticipó (otro tipo de infracción, otro juzgado).

## Señales que conviene revisar siempre

- Campos del formulario impresos pero vacíos: vencimiento de la verificación del equipo, legajo, cargo, código de juzgado.
- Firma del agente: si se ve la misma imagen en distintas piezas, consignar que la copia muestra una representación gráfica. Cotejar en el original si también contiene una firma digital verificable.
- Fecha de creación del PDF (metadatos) posterior a la fecha de emisión declarada.
- Casilleros contradictorios en una constatación automática, como "No identif.: NO" sin que nadie haya detenido el vehículo.
- Datos erróneos: tipo de vehículo, domicilio sin número, número de acta trunco.
- Inconsistencias de la notificación: plazos en días "hábiles" con vencimientos en días corridos, plazos contados desde la emisión y no desde la notificación, horarios o domicilios del juzgado distintos.
- En las imágenes: datos sobreimpresos que no coinciden con lo que se ve (por ejemplo, la leyenda "rojo hace 1 s" junto a un contador que marca 55 de 60). Antes de usarlo como argumento, evaluar el riesgo: una inconsistencia puede leerse en contra del imputado.

## Lotes opcionales y lectura individual

Si el cliente adjunta un acta o la deja en la raíz, seguir el camino individual de arriba. El OCR se intenta únicamente para páginas sin capa de texto útil. Cotejar la imagen y ampliar los campos dudosos aunque el motor haya propuesto un valor. La falta del complemento nunca impide leer un PDF de texto.

Ante un lote, usar el intérprete de la instalación y `.agents/scripts/asistente.py lote <id>` para la bandeja privada `entrada/`, o indicar uno o más archivos después del identificador. Elegir un identificador local sin datos personales. Reanudar con el mismo comando y los mismos archivos. `--sin-ocr` limita la lectura a la capa de texto. Revisar `.privado/lotes/<id>.json` bajo la raíz de datos. El resumen de consola informa totales y el informe privado conserva páginas, regiones en puntos PDF, campos literales, normalizados, método, errores, grupos y posibles discrepancias. Evitar guardar datos del expediente en los logs.

1. Contrastar los grupos con los originales y con los expedientes existentes. Distinguir `paginas_pendientes` (páginas que requieren cotejo) de `actas_con_consultas` (actas con contradicciones o datos por resolver). Una hoja sin número puede quedar pendiente sin pertenecer a un acta. A la inversa, dos páginas legibles pueden discrepar sobre el juzgado. No sumar ambos contadores. Separar las distintas actas por página, conservar la huella del documento completo, detectar contradicciones y no fusionar por dominio. Si un dato está ausente, marcarlo en el análisis. Ante una lectura ambigua, conservar página y región, controlar visualmente y registrar la confirmación aparte. Agrupar las aclaraciones indispensables una sola vez.
2. Una vez confirmados los tres niveles y las páginas, ejecutar `.agents/scripts/asistente.py archivar <id> <nombre-original> <sha256> '{"jait-demo/ejemplo-ana/00-000-00000001-0":[1,2]}'`. Si alguna página queda pendiente o hay datos contradictorios en las páginas asociadas al mismo expediente, revisar la imagen y la evidencia independiente. Registrar solo las verificaciones efectivas en un JSON privado por página y agregar `--cotejo <archivo.json>`. Ejemplo sintético de estructura: `{"3":{"origen":"documento","motivo":"coincide con la referencia de la primera página"}}`. Usar `visual`, `documento` o `usuario` según quién resolvió la duda. El cliente no completa este registro. La explicación adicional se conserva separada de los campos originales. Nunca confirmar por patente solamente. El mapa se arma internamente con las rutas reales de todos los casos que comparten el original. El primero será la referencia. Para un archivo fuera de la bandeja agregar `--origen <ruta>`. Se conserva el archivo externo y se comprueba la copia. En la raíz del clon, aplicar después la regla de traslado del original ya verificado. No eliminar el adjunto de origen del usuario.
3. Un bloqueo o error individual no impide analizar el resto. Revisar huellas de las copias y referencias a páginas en cada análisis. Si cambia un documento repetir el cotejo. Nunca adjuntar a un presentante páginas de otra persona.
4. Resumir por acta lo completado y el impedimento, distinguiendo documentos y expedientes. Respetar el pedido de solo análisis y la aprobación de cada exportación.
