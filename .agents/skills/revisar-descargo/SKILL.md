---
name: revisar-descargo
description: Hace automáticamente la segunda lectura jurídica independiente del escrito antes de entregarlo y después de cada corrección. Registra hallazgos y controla la versión sin exigir al cliente otra aprobación.
---

# Segunda lectura

1. Volver a abrir los originales y la notificación. Reconstruir desde cero identidad, radicación, sucesión de fechas y conducta. Comparar después con el análisis y el escrito. No inferir datos del nombre de archivo. Separar hechos, dichos, omisiones e hipótesis. Revisar dominio, DNI, titular, acuse y juzgado, incluso menciones en el cuerpo. Tratar como crítica cualquier contradicción no explicada.
2. Asumir la perspectiva de quien resuelve. Buscar reconocimiento de hechos, prueba que complete la imputación, peticiones sin fundamento, alternativas incompatibles, afirmaciones genéricas, defensas omitidas y citas sin apoyo literal o temporal. Revisar el orden y condiciones de IX BIS y X. Releer la normativa en fuente oficial. Resolver todo lo verificable. Si solo el interesado puede aclarar algo esencial, agrupar sus pendientes en una única pregunta según el agente.
3. En `analisis.md`, mantener un único bloque de código de tipo `revision` con JSON válido. Obtener huellas con `.agents/scripts/asistente.py huella <archivo>`. Usar los datos reales de la segunda lectura, sin copiar la plantilla. Registrar todas las fechas documentadas en formato ISO y cada pedido en orden. Ejemplo de estructura abreviada:

```revision
{
  "huella": "<SHA-256 del descargo.md>",
  "documentos": {"aviso.pdf": "<SHA-256 del aviso>"},
  "cotejo": {"acta":"<número>","titular":"<presentante>","dominio":"<literal>","juzgado":"<órgano real>","fecha_hecho":"<fecha>"},
  "pedidos": [{"tipo":"principal","seccion":"II","fundamento":"<hecho y argumento>"}],
  "observaciones": [{"gravedad":"importante","evidencia":"<página>","consecuencia":"<riesgo>","decision":"<motivo>","estado":"corregido"}],
  "conclusion":"<objeción principal, respuesta y límites>"
}
```

4. Usar `principal`, `tramite` o `subsidiario` con `condicion` para este último. Un planteo de absolución alternativo a la nulidad sigue siendo defensa principal. Gravedades `critico`, `importante` y `menor`. Un crítico solo se cierra corregido. Un importante admite `justificado` con razones. Si no hay observaciones, registrar una lista vacía. Conservar lo corregido. No incluir datos de la revisión en el escrito.
5. Ejecutar `.agents/scripts/verificar_escritos.py --entrega <descargo.md>`. Ante fallos, corregir y repetir la lectura. Registrar `etapa: revision` mientras queden bloqueos o `etapa: listo` si pasa. Explicar los pendientes al cliente una vez. No calificar de aprobado ni presentado sin su indicación. Al recibir su aprobación explícita ejecutar `.agents/scripts/asistente.py aprobar <descargo.md>` para la versión controlada y aplicar la regla de PDF sin pedir una segunda aprobación. Si pide directamente un documento incompleto, aplicar la salida de borrador.
