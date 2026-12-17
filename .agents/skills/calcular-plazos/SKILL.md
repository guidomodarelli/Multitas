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
3. **Usar un calendario común para todo el expediente.** Seleccionar la sede por la autoridad de juzgamiento confirmada. No usar el domicilio del titular ni el lugar de la infracción. Si hay contradicción documental, resolverla antes de elegir sede. Usar la misma `--sede` en cada tramo (`jait-la-plata`, `jait-azul`, `jait-mar-del-plata`, `jait-lomas-de-zamora` o `general`). El [registro local](references/asuetos-pba.json) separa por sede el ámbito (provincial o municipal), el organismo, el alcance y la fuente de cada exclusión. Incluye el 19/11/2026 para La Plata según el [artículo 1 de la Resolución 516/2026](https://normas.gba.gob.ar/documentos/7KDNZ4cz.pdf) y su [anexo](https://normas.gba.gob.ar/anexos/descargar/o6mgmP17.pdf). También incluye los cierres publicados por InfraccionesBA para Azul (16/12) y para Mar del Plata y Lomas de Zamora (18/12). Esos avisos no indican el año: confirmarlos antes de presentar en el límite. **Ciudad Autónoma de Buenos Aires:** usar `--territorio ar-c --desde <notificación>`. Informa la fecha de control de 40 días corridos (Ley 1217, art. 13) y las limitaciones del calendario local, sin aplicar feriados ni asuetos bonaerenses. Revisar otras exclusiones en fuentes oficiales y pasar las adicionales en `--excluir`. Para sedes sin registro usar `--sede general` con los asuetos que correspondan, previa verificación.

   **Si se discute el cómputo bonaerense de 30 y 15 días**, tanto Claude Code como Codex deben ejecutar una sola comparación con la recepción acreditada y, si existe, la fecha del cupón. Omitir `--cupon` si no hay fecha impresa. No elegir entre los resultados por criterio del agente. Si una constancia o norma descarta una hipótesis, descartarla con su fundamento antes de registrar controles. Si la recepción es posterior al cupón, aclarar la discrepancia documental. Una citación posterior o una ampliación requieren revisar el inicio por separado.

   ```bash
   python .agents/skills/calcular-plazos/scripts/calcular_plazo.py --comparar-pba --desde <recepción> --cupon <fecha> --sede <sede> [--excluir <fechas>]
   ```

   Conservar las hipótesis, el calendario aplicado y la fecha de control más temprana de cada etapa aún plausible en observaciones. No sustituir esa fecha por la última ni confirmar un vencimiento sin respaldo. Si el régimen está comprobado, calcular únicamente el plazo aplicable.

4. **Calcular un plazo individual.**
   ```bash
   python .agents/skills/calcular-plazos/scripts/calcular_plazo.py --desde <DD/MM/AAAA> --dias <N> --tipo habiles|corridos --sede <sede> [--excluir <DD/MM/AAAA>,...]
   ```
   - El día de `--desde` no se cuenta: el plazo corre desde el día siguiente.
   - **Hábiles:** se saltan sábados, domingos, feriados nacionales, días no laborables con fines turísticos, feriados especiales que alcanzan a la Provincia, y los días de `--excluir`.
   - **Corridos:** se cuentan todos los días; si el vencimiento cae en un día inhábil, se corre al siguiente hábil.
   - **Plazos encadenados** (pago voluntario y después descargo): calcular el primero y usar su vencimiento como `--desde` del segundo.
5. **Informar** en el análisis (notas para el presentante): el vencimiento con el día de la semana, la norma de la que sale el plazo, la fecha de inicio usada, los días inhábiles que se saltaron y cualquier diferencia con el plazo que informa la notificación.

Si la fecha impresa y la recepción conducen a resultados distintos, aplicar `alcance.md`. Comparar el cupón, el aviso y las constancias de entrega. Si falta un hecho que la persona pueda conocer, preguntar, por ejemplo, «El cupón indica <fecha> y el aviso registra la recepción el <fecha>. Para revisar el plazo de defensa, ¿recibiste después otra citación para hacer el descargo? Si la recibiste, ¿cuándo te llegó y podés adjuntarla?». Adaptar la pregunta a lo que ya aportó. Una respuesta negativa no acredita por sí sola la inexistencia de una actuación. No pedir que decida entre días hábiles y corridos ni que seleccione una fecha calculada.

Si hay cómputos alternativos por datos o criterios que siguen sin resolverse, distinguir cada hipótesis, su fuente y qué permitiría confirmarla. Registrar los escenarios en el análisis y la fecha más temprana de control con su salvedad en `observaciones`. Dejar vacío el vencimiento afectado (`vencimiento_pago_voluntario`, `vencimiento_descargo` o `vencimiento_recurso`) hasta verificar las premisas que permitan elegir un cómputo. Mantener las otras fechas comprobadas. Evitar presentar una hipótesis como vencimiento cierto o afirmar que la presentación está en plazo sin fundamento.

## Control de despacho y Domicilio Vial Electrónico bonaerense

- Para el despacho inicial del art. 35 inc. g de la Ley 13.927, usar la fecha del hecho con `--dias 60 --tipo habiles` y el calendario acreditado. Comparar el resultado con la constancia de despacho vinculada al acta. Dejar separado el control de recepción y emplazamiento.
- Si la plataforma DVE es el medio de la diligencia, usar la fecha de puesta a disposición y el calendario administrativo. El cálculo ordinario toma el día hábil inmediato posterior, a las 00:00. Si una indisponibilidad acreditada de al menos 24 horas afectó ese cómputo, usar el primer lunes posterior a la rehabilitación y, si es inhábil administrativo, el siguiente hábil. Verificar el supuesto y el texto aplicable antes de usar el resultado. [Resolución 125/2023, Anexo II, capítulo I, puntos 6–8 y capítulo III, punto 2](https://normas.gba.gob.ar/anexos/descargar/LVNEewB6.pdf#page=2)

```bash
python .agents/skills/calcular-plazos/scripts/calcular_plazo.py --dve-disponibilidad <DD/MM/AAAA> --sede <sede> [--excluir <fechas>] [--dve-alta <DD/MM/AAAA>] [--dve-fecha-sistema <DD/MM/AAAA>] [--dve-constancia]
```

- Pasar `--dve-constancia` solo si el original del sistema identifica al destinatario y a la actuación y acompaña el instrumento íntegro. Agregar `--dve-alta` con fecha acreditada y `--dve-fecha-sistema` con la fecha de perfeccionamiento que el sistema informa. Un correo de cortesía o una captura sin acto vinculado no acredita esas premisas.
- Para una caída documentada agregar `--dve-caida <DD/MM/AAAA HH:MM inicio> <DD/MM/AAAA HH:MM rehabilitación>`, con cada fecha y hora entre comillas y en hora administrativa local. Si ocurrió una indisponibilidad posiblemente relevante y falta precisar alguno de los dos extremos o su relación con la actuación, usar `--dve-caida-pendiente` para conservar el cómputo ordinario solo como referencia. Si hay episodios sucesivos, determinar y documentar su efecto antes de confirmar una fecha.
- El modo DVE comprueba la fecha del acto electrónico y señala discrepancias o premisas faltantes. Registrar las constancias en el análisis. Para usar la fecha en `--desde`, primero resolver las salvedades y confirmar qué acto inicia el plazo bajo análisis. La fecha de lectura y el correo de cortesía quedan separados. Si el expediente es de CABA, usar sus propios criterios.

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
