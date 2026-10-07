---
name: analizar-acta
description: Analiza un acta de infracción de tránsito de la Provincia de Buenos Aires (PDF de acta y notificación) antes de redactar el descargo. Extrae texto, metadatos e imágenes, amplía fotos y campos del formulario, arma la tabla de datos con [FALTA], ordena los vicios, crea la carpeta del caso y escribe analisis.md. Usar siempre que el usuario aporte un acta o notificación nueva, pida analizarla o pregunte qué vicios tiene.
---

# Analizar acta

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
   Imprime el directorio de salida, que es temporal por defecto. Revisar todo lo que genera:
   - `texto.txt`: los campos del formulario y el texto de la notificación;
   - `metadatos.json`: el generador y la fecha de creación del PDF. Sirven para contrastar la fecha de creación con la fecha de emisión que declara el acta;
   - `pagina-N.png`: la página completa. Hay que verla, porque los campos vacíos del formulario no aparecen en el texto;
   - `imagen-P-I.png`: las fotos de la infracción, la patente y las firmas.

3. **Ampliar lo que no se lee bien** con coordenadas en píxeles de la imagen original:
   ```bash
   <python de .venv> .agents/skills/analizar-acta/scripts/extraer_acta.py ampliar <imagen.png> X0 Y0 X1 Y1 --escala 2
   ```
   Usarlo para leyendas sobreimpresas (fecha, hora, tiempos de luz roja y amarilla, velocidad), contadores de semáforo, patentes y la ubicación del vehículo respecto de la línea de detención.

4. **Crear la carpeta del caso** según `organizacion-casos.md` (juzgado, persona y acta) y mover allí el acta, conservando el nombre original.

5. **Identificar la infracción en el nomenclador.** Con la skill `verificar-normativa`, buscar el artículo que cita el acta en el Anexo V del Decreto 532/09 (el que dice "refiere al artículo … de la Ley Nacional") y su norma sustantiva en la Ley 24.449. Anotar la escala de UF y la calificación de la falta (leve o grave).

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

   Marcar con **[FALTA]** cada dato que el acta debería tener y no tiene: son insumo directo para la nulidad. Si un dato no figura en los documentos, no inventarlo: usar `[COMPLETAR: …]`.

7. **Calcular los plazos** con la norma verificada (por ejemplo, el art. 35 inc. G del Decreto 532/09 y el art. 35 inc. g de la Ley 13.927). Comparar el cómputo correcto con el que informa la notificación, y si la fecha de recepción es desconocida, dejarla como `[COMPLETAR]`. Si hay que contar días hábiles, avisar que se deben verificar los feriados.

8. **Listar los vicios** ordenados de más fuerte a más débil, cada uno con el dato concreto del acta que lo sustenta.

9. **Escribir el análisis** con `.agents/skills/analizar-acta/assets/plantilla-analisis.md` en la carpeta del acta: `analisis.md`. Después de crear la carpeta y los archivos, ejecutar `python .agents/scripts/verificar_rutas.py` (ver `organizacion-casos.md`).

10. **Avisar al usuario de forma explícita** si el acta no coincide con lo que anticipó (otro tipo de infracción, otro juzgado).

## Señales que conviene revisar siempre

- Campos del formulario impresos pero vacíos: vencimiento de la verificación del equipo, legajo, cargo, código de juzgado.
- Firma del agente: si es una imagen repetida en varias partes del documento, es un facsímil y no una firma digital.
- Fecha de creación del PDF (metadatos) posterior a la fecha de emisión declarada.
- Casilleros contradictorios en una constatación automática, como "No identif.: NO" sin que nadie haya detenido el vehículo.
- Datos erróneos: tipo de vehículo, domicilio sin número, número de acta trunco.
- Inconsistencias de la notificación: plazos en días "hábiles" con vencimientos en días corridos, plazos contados desde la emisión y no desde la notificación, horarios o domicilios del juzgado distintos.
- En las imágenes: datos sobreimpresos que no coinciden con lo que se ve (por ejemplo, la leyenda "rojo hace 1 s" junto a un contador que marca 55 de 60). Antes de usarlo como argumento, evaluar el riesgo: una inconsistencia puede leerse en contra del imputado.
