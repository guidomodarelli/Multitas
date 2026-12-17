---
name: revisar-descargo
description: Hace automáticamente la segunda lectura jurídica independiente del escrito antes de entregarlo y después de cada corrección. Registra hallazgos y controla la versión sin exigir al cliente otra aprobación.
---

# Segunda lectura

1. Volver a abrir los originales y la notificación. Reconstruir desde cero identidad, radicación, sucesión de fechas y conducta. Comparar después con el análisis y el escrito. No inferir datos del nombre de archivo. Separar hechos, dichos, omisiones e hipótesis. Revisar dominio, DNI, titular, acuse y juzgado, incluso menciones en el cuerpo. Tratar como crítica cualquier contradicción no explicada. Rehacer el [cotejo de notificación, acta y prueba](../analizar-acta/references/cotejo-acta.md) sobre las piezas pertinentes. Verificar que cada fecha inicial usada corresponda a la actuación que dispara el plazo, incluido el perfeccionamiento del DVE si aplica. Buscar una constancia que descarte cada objeción de titularidad o atribución y comprobar figura, inciso y escala por cargo. Dejar el resultado y su incidencia en la matriz antes de aprobar la redacción.
2. Asumir la perspectiva de quien resuelve. Buscar reconocimiento de hechos, prueba que complete la imputación, peticiones sin fundamento, alternativas incompatibles, afirmaciones genéricas, defensas omitidas y citas sin apoyo literal o temporal. Revisar el orden y condiciones de IX BIS y X. Releer la normativa en fuente oficial. Resolver todo lo verificable. Si solo el interesado puede aclarar algo esencial, agrupar sus pendientes en una única pregunta según el agente.
3. En `analisis.md`, mantener un único bloque de código de tipo `revision` con JSON válido. Obtener huellas con `.agents/scripts/asistente.py huella <archivo>`. Usar los datos reales de la segunda lectura, sin copiar la plantilla. Registrar todas las fechas documentadas en formato ISO y cada pedido en orden. Ejemplo de estructura abreviada:

```revision
{
  "huella": "<SHA-256 del descargo.md>",
  "documentos": {"aviso.pdf": "<SHA-256 del aviso>"},
  "cotejo": {"acta":"<número>","titular":"<presentante>","dominio":"<literal>","juzgado":"<órgano real>","fecha_hecho":"<fecha>"},
  "pedidos": [{"tipo":"principal","seccion":"II","defensa":"<id de ficha incluida>","fundamento":"<hecho y argumento>"}],
  "observaciones": [{"gravedad":"importante","evidencia":"<página>","consecuencia":"<riesgo>","decision":"<motivo>","estado":"corregido"}],
  "conclusion":"<objeción principal, respuesta y límites>"
}
```

4. Usar `principal`, `tramite` o `subsidiario` con `condicion` para este último. Un planteo de absolución alternativo a la nulidad sigue siendo defensa principal. Gravedades `critico`, `importante` y `menor`. Un crítico solo se cierra corregido. Un importante admite `justificado` con razones. Si no hay observaciones, registrar una lista vacía. Conservar lo corregido. No incluir datos de la revisión en el escrito.
5. Ejecutar `.agents/scripts/verificar_escritos.py --entrega <descargo.md>`. Ante fallos, corregir y repetir la lectura. Registrar `etapa: revision` mientras queden bloqueos o `etapa: listo` si pasa. Explicar los pendientes al cliente una vez. No calificar de aprobado ni presentado sin su indicación. Al recibir su aprobación explícita ejecutar `.agents/scripts/asistente.py aprobar <descargo.md>` para la versión controlada y aplicar la regla de PDF sin pedir una segunda aprobación. Si pide directamente un documento incompleto, aplicar la salida de borrador.

## Matriz y fuentes obligatorias en el mismo objeto de revisión

El agente completa estas listas durante la preparación y las contrasta en la segunda lectura. No delegarlas en el cliente. La siguiente estructura amplía el ejemplo abreviado de arriba.

- `fuentes` incluye una fila por pasaje con `norma`, `articulo`, `inciso` si aplica, `cuerpo` o anexo, `version`, `version_hecho`, `aplicabilidad` si difieren, `consulta` ISO, `url` exacta, `texto` del pasaje examinado, `cita` si hay transcripción y `criterio` que explica el contraste jurídico. Si falta destino preciso describir `limitacion`. Repetir la URL completa en una celda de la tabla de fuentes.
- `defensas` incluye por cargo todas las fichas evaluadas con `id` único, `cargo`, `hecho`, `pagina`, `prueba`, `objecion` incluida la evidencia adversa, `solidez`, `decision` (incluir o descartar), `motivo`, `seccion` y `fuente` (URL registrada). Solidez alta con prueba directa sin contradicción, media si existe interpretación alternativa, baja si la premisa es débil e insuficiente si falta una premisa esencial. Descartar esta última. Las defensas quedan ordenadas y los riesgos consignados en el análisis, incluidos atenuantes y vías alternativas. Para velocidad registrar también `control_equipo` y `senalizacion`, con resultados y límites.
- Cada pedido de fondo identifica su `defensa` por id. Si la solicitud se sostiene en varios argumentos, registrar los demás identificadores en `apoyos`. Ningún argumento incluido puede quedar sin petición. Conservar en la matriz interna los hechos contrarios al planteo. Verificar que el escrito no reintroduzca planteos descartados. Contrastar el contenido de las paráfrasis con el pasaje, no solo los enlaces.

Para prueba compartida usar en `documentos` la ruta relativa a `juzgados/` y en `paginas_compartidas` la misma ruta como clave con la lista de páginas de este caso. Para originales propios usar solo el nombre. Nunca marcar como adjunto individual un archivo compartido.

Ante una fuente pendiente o inaccesible registrar `estado` en la ficha y retirar la cita hasta su verificación. Si corresponde cuestionar la ausencia de verificación individual de un cinemómetro, identificar ese supuesto en la defensa con `"supuesto": "sin-verificacion"`. Documentar `control_equipo` con `estado`, `evidencia`, intervalo y alcance. Usar `compatible` solo si la comprobación individual cubre el equipo y la fecha del hecho. Una coincidencia de serie aislada no alcanza. Si la cobertura es compatible, descartar la alegación de inexistencia y revisar también el texto libre. La comprobación estructurada no interpreta el contenido jurídico de la prosa.
