---
name: redactar-descargo
description: Redacta o corrige el escrito de descargo (descargo.md, en la carpeta del acta) contra un acta de infracción de tránsito de la Provincia de Buenos Aires o de la Ciudad Autónoma de Buenos Aires (con los recursos de su módulo), a partir del análisis del acta, con la estructura obligatoria, argumentos según el tipo de infracción (velocidad o semáforo), citas verificadas e hipervínculos a fuentes oficiales en el cuerpo, sin anexo de enlaces. Usar siempre que el usuario pida redactar, armar, completar, corregir o mejorar un descargo, o agregar o quitar argumentos de un escrito.
---

# Redactar descargo

Antes de aplicar criterios locales, resolver la competencia de **cada** acta según `.agents/rules/alcance.md`. Los criterios bonaerenses de esta guía requieren cobertura de `ar-b`. Para la Ciudad Autónoma de Buenos Aires (`ar-c`), reemplazar esas guías por `territorios/ar-c/reglas.md`, `plantilla-descargo.md`, `argumentos.md` y `fuentes.md`: destinatario Controlador Administrativo de Faltas, domicilio legal en la Ciudad y dirección electrónica (Ley 1217, art. 16), estructura I a V. Nunca mezclar fórmulas, normas o calendarios de las dos jurisdicciones.

Los archivos de esta skill están en `.agents/skills/redactar-descargo/`. Antes de empezar, leer y aplicar:
- `.agents/rules/redaccion-escrito.md`: encabezado, estructura I–X, calidad y links;
- `.agents/rules/verificacion-normativa.md`;
- `.agents/rules/formato-salida.md`;
- `.agents/rules/organizacion-casos.md`.

## Requisito previo

Tiene que existir el análisis del acta (`analisis.md` en la carpeta del acta). Si no existe, ejecutar primero la skill `analizar-acta`. Antes de preparar o corregir una entrega, completar los [cotejos de notificaciones, titularidad, atribución fotográfica e imputación](../analizar-acta/references/cotejo-acta.md) que correspondan a los cargos. Reutilizar las constancias de análisis anteriores y completar los controles omitidos para esta versión.

## Pasos

1. **Partir de la plantilla** `.agents/skills/redactar-descargo/assets/plantilla-descargo.md` y guardarla en la carpeta del acta como `descargo.md`. Si el descargo ya existe, editarlo en lugar de rehacerlo.
2. **Completar el encabezado** sin exigir título ni bloque separado de causa, acta y dominio; respetar su omisión si la solicita el usuario. Usar el encabezado con «SEÑOR JUEZ ADMINISTRATIVO DE INFRACCIONES DE TRÁNSITO», la línea «PROVINCIA DE BUENOS AIRES – JURISDICCIÓN <jurisdicción correspondiente>» y «S/D» en negrita. Identificar adicionalmente el juzgado real de radicación, también en causas municipales. Empezar la presentación con «Por la presente, yo,». Completar los datos personales solo con nombre, DNI y domicilio real, con la fórmula "en la causa de referencia a acta de infracción número <N° de acta>". Sin domicilio procesal, domicilio electrónico ni patrocinio. Usar primera persona del presentante: «me presento y digo».
3. **Definir primero la estrategia** y registrarla en `analisis.md`: priorizar nulidad y las defensas que dejen sin efecto la imputación. Revisar en cada caso los eximentes, atenuantes y alternativas del catálogo, incluido el régimen especial si hay alcoholemia. Documentar qué se pide, con qué prueba, qué se descarta y por qué. Fundar los pedidos subsidiarios en IX BIS y reiterarlos brevemente en el petitorio, según la regla de redacción. Para el 50 %, evaluar su habilitación o restitución conforme a esa regla, comprobar disponibilidad y condiciones y explicar los efectos del eventual pago. Consultar los modelos pertinentes y verificar sus citas. **Elegir los argumentos** en `.agents/skills/redactar-descargo/references/argumentos.md` según la infracción y el expediente:
   - Apoyar cada argumento en un hecho concreto verificable del acta, del expediente o de la prueba propia. En PBA, vincular IV con cada aviso o emplazamiento y su perjuicio, II o III con identidad y precisión de la imputación, VI con la atribución del registro y VIII con el pedido de prueba delimitado. En Ciudad, usar los apartados III y IV de su plantilla. Llevar al petitorio el efecto que se pide por cada defensa. Si falta documentación para un atenuante, registrar qué se necesita y evitar afirmar el hecho como acreditado.
   - Ordenarlos del más fuerte al más débil dentro de cada sección y verificar que ninguno contradiga a otro ni reconozca la autoría.
   - En actas de velocidad, comprobar que el análisis incluya el control de registros oficiales previsto en `.agents/skills/verificar-normativa/references/control-cinemometros.md`; completarlo si falta. Adaptar el acápite VI y las referencias de otros acápites a sus resultados. Si existe una verificación compatible con la fecha del hecho, reconocerla y evitar alegar su inexistencia. Si la vigencia publicada no cubre el hecho, precisar el intervalo sin descartar certificados intermedios no localizados. Evaluar su impacto en la nulidad o absolución y en la petición económica subsidiaria sin prometer un resultado.
   - En actas de velocidad, comprobar y completar la revisión de `.agents/skills/verificar-normativa/references/senalizacion.md` antes de desarrollar el acápite V. Usar el supuesto normativo y la evidencia del caso; distinguir la anticipación mínima de 500 metros de la advertencia general y no presentar estimaciones cartográficas o imágenes actuales como prueba exacta de la situación al hecho.
   - Los argumentos que se presentan "a todo evento" (por ejemplo, la fase amarilla) van como hipótesis subsidiarias, con la salvedad "sin reconocer hecho alguno".
4. **Verificar cada cita** con la skill `verificar-normativa`, aunque el argumento venga del catálogo: el catálogo indica dónde buscar, no reemplaza la verificación. Si la norma no respalda el argumento, se descarta y se anota en el análisis.
5. **Aplicar el cierre y agregar los links:** sustituir todo bloque de despedida y firma por las dos líneas fijadas en la regla de redacción: "A la espera de una resolución favorable a lo solicitado." y "Saludo a Ud. Atentamente"; el escrito termina con ese cierre. Agregar hipervínculos en la primera mención de cada norma y en las referencias a otros artículos, siguiendo `formato-salida.md`. No agregar anexo de normativa, página de enlaces ni tabla final de fuentes; registrar las fuentes únicamente en el análisis interno.
6. **Seleccionar la prueba y actualizar el análisis.** Conservar vista del expediente existente y documental propia. Justificar cada exhibición o diligencia adicional con su utilidad defensiva y el riesgo de fortalecer la imputación; retirar pedidos generales a organismos y pericias sin objetivo concreto, también del cuerpo y petitorio. No confundir falta en la copia con inexistencia. Pedir contradicción de cualquier nueva prueba. Registrar los pedidos conservados y retirados, argumentos descartados, notas para el presentante (máximo 10) y fuentes verificadas.
7. **Revisar antes de entregar:** ejecutar `python .agents/scripts/verificar_escritos.py <carpeta del acta>/descargo.md`, que controla automáticamente el encabezado, las secciones, el cierre, los `[VERIFICAR]`, los dominios oficiales, que no haya anexo, que el escrito termine con el cierre, que cada norma enlazada figure en "Fuentes normativas verificadas" de `analisis.md` y los fragmentos `#:~:text=`. Después repasar la lista de abajo, que también cubre lo que el script no puede juzgar.
8. **Segunda lectura obligatoria.** Ejecutar automáticamente la skill `revisar-descargo` antes de entregar y tras cada cambio. No exigir que el cliente la invoque.
9. **No generar PDF.** Aplicar `formato-salida.md`: el PDF solo se ofrece, con la herramienta de preguntas, cuando el usuario confirma que el escrito está bien. Si el `.md` ya tenía PDF, avisar que quedó desactualizado.

## Revisión antes de entregar

- [ ] El encabezado contiene la fórmula obligatoria, la jurisdicción del expediente, **S/D** y «Por la presente, yo,»; identifica el juzgado real de radicación.
- [ ] El encabezado no tiene domicilio procesal, domicilio electrónico, patrocinio ni marcadores `[COMPLETAR]`.
- [ ] Dice "en la causa de referencia a acta de infracción número <N° de acta>", con el número completo.
- [ ] Están las secciones I a X; la VII (prescripción) se omite o queda como reserva si no aplica.
- [ ] Ninguna cita queda sin verificar y no aparece "[VERIFICAR]".
- [ ] Cada norma tiene link en su primera mención y las fuentes quedan registradas en el análisis interno. El descargo no tiene anexo de normativa ni página o listado final de enlaces.
- [ ] El escrito mantiene la primera persona del presentante en el encabezado, el relato propio, los argumentos, las solicitudes, las reservas y el cierre; no altera la voz de terceros ni de citas literales.
- [ ] Se priorizó la nulidad y se registró la evaluación en el análisis; el pedido subsidiario del 50 %, incluso vencido o no disponible, se justifica por la incertidumbre del resultado y las circunstancias del caso, con sus condiciones y limitaciones verificadas.
- [ ] Se evaluaron eximentes, atenuantes y alternativas. Los pedidos aplicables se fundaron con prueba y se reflejan en IX BIS y el petitorio. Ante ausencia de un atenuante acreditable, se funda el mínimo cuando procede. El análisis explica las exclusiones.
- [ ] Cada pedido de prueba tiene finalidad defensiva y evaluación de riesgo; no quedan pedidos generales a organismos ni pericias automáticas en el cuerpo, sección VIII o petitorio.
- [ ] Ningún argumento reconoce hechos ni la autoría.
- [ ] El escrito termina con las dos líneas obligatorias del cierre, sin fórmula judicial, línea de firma ni bloque final de nombre y DNI.
- [ ] Los `[COMPLETAR]` restantes (fuera del encabezado) se informan al usuario.
