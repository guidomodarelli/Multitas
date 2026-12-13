# Regla: organización de los casos (juzgado, persona y acta)

Cada caso (documentos de entrada y entregables) se guarda dentro de la carpeta `juzgados/`, en tres niveles: juzgado, persona afectada y acta. Los nombres son cortos a propósito para que el repositorio funcione en Windows sin configuración extra (ver **Largo máximo de las rutas**).

```
juzgados/<juzgado>/<persona>/<N° de acta>/
├── <acta y notificación originales>.pdf
├── descargo.md
└── analisis.md
```

Ejemplo: `juzgados/faltas-3-avellaneda/ejemplo-ana/00-000-00000001-0/descargo.md`.

## Niveles

Los patrones exactos (regex) de cada nivel están en la tabla **"Rutas y nombres de los casos"** de `AGENTS.md`, que es la referencia, y los controla `.agents/scripts/verificar_rutas.py`. Si se cambia un patrón, actualizar los tres lugares: esta regla, la tabla y el script.

- **Carpeta raíz de casos: `juzgados/`.** Todas las carpetas de juzgado van adentro de ella. La carpeta reservada `por-identificar` se usa exclusivamente al organizar documentación existente de casos ya resueltos sin titular o autoridad de juzgamiento confirmados, conservando los niveles `<persona>/<acta>/<archivo>`. No se usa para casos nuevos.
- **Juzgado: `<tipo>-<número>-<partido>`; si el documento no indica número, `<tipo>-<partido>`.** Es el juzgado donde radica la causa según la notificación. No se repite la palabra "juzgado", porque ya está en la carpeta raíz. Tipos:
  - `faltas`: Juzgado de Faltas Municipal. Por ejemplo, "Juzgado de Faltas Municipal N° 3" de Avellaneda corresponde a `faltas-3-avellaneda`.
  - `jait`: Juzgado Administrativo de Infracciones de Tránsito provincial. Por ejemplo, `jait-1-la-plata`.
  - `uacf`: Unidad Administrativa de Control de Faltas de la Ciudad Autónoma de Buenos Aires, instancia del Controlador Administrativo de Faltas. Por ejemplo, `uacf-caba`.
  - `pcyf`: Justicia Penal, Contravencional y de Faltas de la Ciudad, si se pidió el pase. Por ejemplo, `pcyf-caba`. Ese circuito está fuera de alcance para redactar.
  - Para otro tipo de juzgado, usar una abreviatura corta y clara, y agregarla a esta lista.
  - No inventar el número del juzgado: omitirlo cuando no esté informado (por ejemplo, `jait-azul`). Si tampoco se puede identificar la autoridad de juzgamiento de un caso nuevo, consultarla al usuario con la herramienta de preguntas y esperar su respuesta, sin deducirla solo del lugar de la infracción. El archivo por identificar indicado abajo se limita a documentación existente de casos ya resueltos.
- **Persona: `<apellido>-<primer nombre>`.** Es la persona a quien se le imputa el acta. Por ejemplo, "Ana María Ejemplo" corresponde a `ejemplo-ana`. Si ya existe otra persona con el mismo apellido y primer nombre en ese juzgado, agregar el segundo nombre o la inicial (`ejemplo-ana-m`).
- **Acta: el número de acta completo, con dígito verificador, sin prefijo.** Por ejemplo, `00-000-00000001-0`. Esa carpeta es el expediente del caso y reúne todo lo que se vaya sumando:
  - documentos de entrada: acta, notificación, sobre o acuse;
  - entregables: `descargo.md` y `analisis.md`, y sus PDF (`descargo.pdf`, `analisis.pdf`) si se generaron;
  - actuaciones posteriores: constancia de presentación con cargo, resolución del juzgado, recursos;
  - prueba aportada: fotos, constancias.

## Datos faltantes en casos nuevos

- Revisar primero el acta, la notificación y la información aportada. Consultar al usuario los datos relevantes que falten para organizar o preparar el caso, sin volver a pedir lo que ya esté confirmado.
- Preguntar con `AskUserQuestion` en Claude Code. En Codex, escribir la pregunta en el chat y terminar el turno hasta la respuesta, sin usar `request_user_input` ni `request_user_input_async` (ver **Herramienta de preguntas** en `AGENTS.md`).
- Si falta identificar el juzgado, la persona o el número de acta, esperar la respuesta antes de crear la carpeta o mover los originales. Conservarlos mientras tanto en su ubicación de entrada y continuar solo con tareas independientes. Esta espera es la excepción temporal a la regla de no dejar documentos en la raíz.
- No usar `juzgados/por-identificar/`, `sin-titular` ni datos inventados para un caso nuevo. La falta de respuesta no autoriza a clasificarlo por suposición.
- Distinguir los datos que el usuario puede aportar de las omisiones del acta: una aclaración del usuario no subsana ni borra una omisión documental que deba registrarse como `[FALTA]`.

## Seguimiento de estado y vencimientos

Para los casos nuevos usar el bloque completo de la plantilla de análisis. Separar el alcance (`analisis` o `descargo`), la etapa de trabajo (`recibido`, `pendiente-documentacion`, `analisis`, `redaccion`, `revision`, `listo`) y el estado procesal. Un pedido de solo análisis no exige escrito. Registrar separadamente hecho, emisión, despacho, recepción fehaciente, cupón, presentación, resolución, su notificación y vencimientos, con fuente y motivo en la tabla interna. Un cupón no acredita recepción. El seguimiento acepta `--umbral 1|3|5|10|15` y `--vista-previa` para detectar casos históricos ambiguos sin modificarlos.

Cada `analisis.md` empieza con un bloque de datos de seguimiento entre líneas `---`. No se imprime en el PDF. Lo lee `python .agents/scripts/estado_casos.py`, que lista los casos activos ordenados por vencimiento y marca los vencidos, los urgentes (5 días hábiles o menos) y los que no tienen fecha.

```
---
estado: en-preparacion
tipo_infraccion: semaforo
fecha_hecho: 2026-07-02
fecha_notificacion:
vencimiento_pago_voluntario:
vencimiento_descargo:
observaciones: falta la fecha de recepción de la notificación
---
```

- `estado`: `en-preparacion`, `presentado`, `pendiente-resolucion`, `en-recurso`, `resuelto` o `archivado`. Se actualiza cuando el usuario informa que presentó el escrito o que hubo resolución.
- `tipo_infraccion`: conductas de la jurisdicción separadas por comas.
- Fechas en formato `AAAA-MM-DD`. Un dato desconocido queda vacío; nunca se inventa. Los vencimientos se calculan con la skill `calcular-plazos` y solo se completan cuando la fecha de notificación fehaciente es conocida.
- `observaciones` contiene una línea con lo que falta para controlar el plazo o el dato relevante del estado. Si hay varias hipótesis, registrar ahí la referencia de control más temprana y qué falta resolver. Mantener vacío el vencimiento incierto y conservar los que estén respaldados. La salvedad debe seguir visible al mostrar las demás fechas.
- Al empezar a trabajar en un caso, o cuando el usuario pregunta qué está pendiente, ejecutar `python .agents/scripts/estado_casos.py` (con `--todos` incluye los casos cerrados; con `--alertas` muestra solo los vencidos, urgentes y sin fecha) e informar las alertas.

## Nombres

- **Archivos de los entregables:** `descargo.md` y `analisis.md`, sin el número de acta: la carpeta ya lo identifica. Si se generan otros escritos del mismo caso, usar nombres cortos y descriptivos (`recurso-apelacion.md`).
- **Formato de los nombres de carpeta y archivo:** minúsculas, palabras separadas con guiones, sin tildes ni eñes (`ñ` pasa a `n`), sin espacios, sin símbolos como `°` o `N°`, y sin palabras de relleno ("de", "del", "la").
- **Documentos de entrada.** Cuando el usuario deja un acta o una notificación en la raíz del proyecto, el agente la mueve a la carpeta del acta confirmada. Conserva el nombre original, salvo que la ruta supere el largo máximo. Para el ingreso individual desde la raíz, seguir el traslado verificado de `analizar-acta`. Solo retirar la entrada después de comprobar las huellas del original y de la copia. Siempre conservar el adjunto externo del usuario en su ubicación de origen.
- **Versionado de los documentos:** en el clon histórico sin migrar, los documentos de entrada (actas, notificaciones, fotos, constancias), incluidos los PDF, **se versionan en git**: son la prueba original y el repositorio es privado. Los PDF generados a partir de un `.md` (`descargo.pdf`, `analisis.pdf` u otro `<entregable>.pdf` con un `.md` del mismo nombre al lado) **no se versionan**, porque se regeneran. `.gitignore` excluye los nombres habituales y `verificar_rutas.py` detecta cualquier otro PDF generado que se haya agregado por error. Si el repositorio dejara de ser privado, hay que revisar esta regla antes de cualquier push.
- **Reutilizar carpetas existentes:** antes de crear una carpeta, revisar si ya existe una para ese juzgado, esa persona o esa acta, y usarla. No crear variantes del mismo nombre.

## Largo máximo de las rutas (compatibilidad con Windows)

Windows limita las rutas a 260 caracteres, contando la carpeta donde se clona el repositorio. Para que el repositorio funcione en cualquier máquina sin activar `core.longpaths`:

- **Ninguna ruta relativa del repositorio puede superar los 100 caracteres.** Con ese máximo, el repositorio se puede clonar en cualquier carpeta de hasta 158 caracteres.
- **Verificarlo** después de crear, mover o renombrar archivos, y siempre antes de un commit:
  ```bash
  python .agents/scripts/verificar_rutas.py
  ```
  El script revisa los archivos versionados y los nuevos no ignorados. Si alguna ruta se pasa del máximo, la informa y sale con error: hay que acortarla antes de commitear.
- `core.longpaths` (ver `entorno.md`) queda solo como respaldo, no como solución.

## Raíz del proyecto

En el clon se permiten también `entrada/` y `.privado/` locales excluidos de Git. El resto de la raíz contiene `AGENTS.md`, `.gitignore`, `.agents/`, `.claude/` (Claude Code), `.codex/` (Codex), `juzgados/` y el entorno virtual `.venv/` (excluido de git). Ningún documento de un caso queda fuera de su carpeta de acta.

## Organización de archivos existentes

- Si el usuario pide solo organizar casos ya resueltos, conservar los escritos y documentos en sus formatos originales, sin revisarlos jurídicamente, reescribirlos ni crear análisis nuevos. Las carpetas que el usuario excluya permanecen en su ubicación original, sin modificaciones.
- Modelos, capacitación y referencias generales se archivan en `.agents/materiales/`, separados de los expedientes: los escritos modelo en `modelos/` y el resto en `referencias/`. Se conservan sus contenidos. Cada archivo se nombra según su contenido, no según su nombre original ni la persona del caso del que salió: tipo de escrito o material, planteo o tema y, si hace falta distinguirlo, la jurisdicción (por ejemplo, `descargo-nulidad-notificacion-fuera-de-60-dias.docx`, `capacitacion-prorroga-de-jurisdiccion.png`). Formato: minúsculas, palabras separadas con guiones, sin tildes, eñes ni datos personales, dentro del máximo de 100 caracteres.
- Solo los documentos existentes de casos ya resueltos cuyo titular o juzgado no pueda identificarse se archivan provisionalmente en `juzgados/por-identificar/<persona>/<acta>/`. Esto indica falta de datos de clasificación, no que el caso esté sin resolver. Se registra qué dato falta para reubicarlos.
- La documentación compartida por varias actas (por ejemplo, un informe que reúne varias actas, o el DNI y la cédula del titular) se guarda una sola vez, en la carpeta de una de las actas que abarca, como acta de referencia. En el `analisis.md` de esa acta, o en el mensaje del commit si no hay análisis, se registran las demás actas que comprende. No se duplica ni se atribuye automáticamente a todos los titulares.
- En una importación se comprueba la integridad de cada archivo antes y después del traslado (SHA-256), y el commit del traslado deja registrado el origen y el destino de cada uno (git conserva los renombres). No se sobrescriben documentos repetidos; solo se elimina una copia cuando su SHA-256 coincide con otra que se conserva.

La guía `.agents/docs/datos.md` describe las consultas por chat, la migración por copia verificada y la restauración en una carpeta alternativa. Si se elige una raíz externa, mantener todos los expedientes nuevos, originales y derivados bajo esa raíz. La configuración y la ubicación privada no se publican. No eliminar los documentos históricos del clon.
