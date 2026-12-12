---
name: calcular-plazos
description: Calcula vencimientos de plazos (pago voluntario, descargo, recursos) en días hábiles o corridos con los feriados oficiales de Argentina y los asuetos locales, para actas de infracción de tránsito de la Provincia de Buenos Aires. Usar siempre que haya que calcular, controlar o informar un plazo o una fecha de vencimiento, al analizar la notificación de un acta o cuando el usuario pregunte hasta cuándo puede presentar algo.
---

# Calcular plazos

Antes de aplicar criterios locales, resolver la competencia de **cada** acta según `.agents/rules/alcance.md`. Los criterios bonaerenses de esta guía requieren cobertura de `ar-b`.

Los comandos se ejecutan desde la raíz del proyecto. El script usa solo la biblioteca estándar, así que funciona con cualquier Python 3.10 o superior, sin `.venv`. Antes de empezar, leer y aplicar `.agents/rules/verificacion-normativa.md`: el plazo y su forma de cómputo salen de la norma verificada, no de este cálculo.

## Pasos

1. **Identificar el plazo en la norma verificada** (skill `verificar-normativa`): cantidad de días, si son hábiles o corridos y desde cuándo corren. Por ejemplo, el art. 35 inc. G del Decreto 532/09 fija 30 días para el pago voluntario desde la notificación y 15 días para el descargo desde el día siguiente al vencimiento del pago voluntario.
2. **Confirmar la fecha de inicio** con un documento: la fecha de recepción de la notificación (aviso de retorno, sobre, captura del correo). Si no consta, preguntarla al usuario con la herramienta de preguntas (ver `AGENTS.md`); no suponerla.
3. **Calcular:**
   ```bash
   python .agents/skills/calcular-plazos/scripts/calcular_plazo.py --desde <DD/MM/AAAA> --dias <N> --tipo habiles|corridos [--excluir <DD/MM/AAAA>,...]
   ```
   - El día de `--desde` no se cuenta: el plazo corre desde el día siguiente.
   - **Hábiles:** se saltan sábados, domingos, feriados nacionales, días no laborables con fines turísticos, feriados especiales que alcanzan a la Provincia, y los días de `--excluir`.
   - **Corridos:** se cuentan todos los días; si el vencimiento cae en un día inhábil, se corre al siguiente hábil.
   - **Plazos encadenados** (pago voluntario y después descargo): calcular el primero y usar su vencimiento como `--desde` del segundo.
4. **Asuetos locales:** buscar en fuentes oficiales los asuetos provinciales o municipales del partido del juzgado que caigan dentro del plazo y agregarlos con `--excluir`. El script no los conoce.
5. **Informar** en el análisis (notas para el presentante): el vencimiento con el día de la semana, la norma de la que sale el plazo, la fecha de inicio usada, los días inhábiles que se saltaron y cualquier diferencia con el plazo que informa la notificación.

Si la fecha impresa y la recepción conducen a resultados distintos, aplicar `alcance.md`. Comparar el cupón, el aviso y las constancias de entrega. Si falta un hecho que la persona pueda conocer, preguntar, por ejemplo, «El cupón indica <fecha> y el aviso registra la recepción el <fecha>. Para revisar el plazo de defensa, ¿recibiste después otra citación para hacer el descargo? Si la recibiste, ¿cuándo te llegó y podés adjuntarla?». Adaptar la pregunta a lo que ya aportó. Una respuesta negativa no acredita por sí sola la inexistencia de una actuación. No pedir que decida entre días hábiles y corridos ni que seleccione una fecha calculada.

Si hay cómputos alternativos por datos o criterios que siguen sin resolverse, distinguir cada hipótesis, su fuente y qué permitiría confirmarla. Registrar los escenarios en el análisis y la fecha más temprana de control con su salvedad en `observaciones`. Dejar vacío el vencimiento afectado (`vencimiento_pago_voluntario`, `vencimiento_descargo` o `vencimiento_recurso`) hasta verificar las premisas que permitan elegir un cómputo. Mantener las otras fechas comprobadas. Evitar presentar una hipótesis como vencimiento cierto o afirmar que la presentación está en plazo sin fundamento.

## Feriados oficiales (se actualizan solos)

- **Fuente:** el JSON oficial que usa `https://www.argentina.gob.ar/feriados`, en `https://www.argentina.gob.ar/sites/default/files/holidays-<año>-es.json`. No hace falta cargarlos a mano.
- **Actualización automática:** el script conserva las referencias de distribución y guarda cada actualización en `.privado/calendarios/feriados-<año>.json` dentro de los datos activos, con la fuente, la fecha de consulta y el criterio. Lo descarga si falta, y vuelve a descargar el año en curso y los futuros si la consulta tiene más de 30 días, para tomar traslados o feriados especiales nuevos. Para forzarlo:
  ```bash
  python .agents/skills/calcular-plazos/scripts/calcular_plazo.py --actualizar <año>
  ```
- **Criterio de clasificación:**
  - `inhabiles`: feriados inamovibles y trasladables, días turísticos y feriados especiales que mencionan "Provincia de Buenos Aires".
  - `no_laborables_optativos`: días religiosos u optativos, que **sí** se computan como hábiles.
  - `especiales_otras_jurisdicciones`: feriados especiales de otras jurisdicciones, por ejemplo uno solo para CABA o Córdoba.
  - Un tipo desconocido se trata como inhábil y queda marcado "revisar", para no vencer un plazo antes de tiempo.
- **Si el año todavía no está publicado** (el Gobierno publica cada año durante el anterior), el script no calcula y lo explica. Nunca supone los feriados. Si la descarga falla pero hay datos guardados, los usa y avisa.
- **Versionar los cambios** que el script haga en `references/` junto con el trabajo que los motivó.
