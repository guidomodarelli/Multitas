---
name: analizar-resolucion
description: Registra la versión presentada, el cargo, una resolución total o parcial y sus actuaciones posteriores. Mantiene el seguimiento de recursos con fechas verificadas sin interponerlos automáticamente.
---

# Seguimiento de actuaciones

1. Identificar acta y órgano con los originales. Si se informa una presentación, guardar la constancia o registrar expresamente que falta. Preservar la versión efectivamente presentada como archivo independiente. No reconstruirla desde el borrador ni sustituirla por la copia actual. Comparar su huella con la versión aprobada si existe.
2. Para una resolución, cotejar emisor, órgano competente, expediente, fecha, recepción y parte dispositiva. Identificar cada cargo y planteo por separado, incluidos los omitidos, con resultado, página y pasaje o límite observado. Distinguir la decisión de los fundamentos e indicar la acción concreta que sigue.
3. Aplicar `verificar-normativa` y `calcular-plazos` para estudiar vías, autoridad, requisitos y cómputo. Sin constancia no inventar fechas. Sin cobertura evitar criterios de otras jurisdicciones. No presentar escritos ni considerar firme una resolución por silencio del usuario.
4. Preparar **internamente** el objeto de la actuación en un JSON temporal dentro de la ubicación privada. Ejecutar `.agents/scripts/asistente.py version-caso <juzgado/persona/acta>` al iniciar y `.agents/scripts/asistente.py actuacion <juzgado/persona/acta> <version> <json>` al guardar. Si cambió la versión, releer antes de decidir. Se registran en `analisis.md` la cronología, las referencias y la próxima acción.
5. Tipos de actuación, con `fecha` ISO en todos los casos.
   - `presentacion` con `medio` y, si existen, los nombres de archivo `presentado` y `cargo`.
   - `resolucion` con `autoridad`, `documento`, `dispositivo`, `accion`, `resultado` (favorable, parcial, desfavorable o indeterminado) y lista de `planteos` con `id` de la ficha, `pagina`, `pasaje` y `resultado` (acogido, rechazado, omitido o indeterminado). Incluir `notificacion` y `constancia` juntas. El `vencimiento` requiere `computo` documentado.
   - `recurso` ya presentado con `medio`, `fundamento` y `autoridad`. Conservar copia y cargo si constan.
   - `cierre` con `motivo` cuando se haya comprobado el resultado final.
6. Controlar el estado resultante y comunicar la próxima acción sin exponer información de otros expedientes. No modificar automáticamente el catálogo por una resolución particular.
