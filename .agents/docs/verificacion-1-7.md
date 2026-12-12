# Verificación por criterio · versión de ensayo 1.7.0

**Corte del 12 de diciembre de 2026.** Programa [435958c](https://github.com/guidomodarelli/Redaccion-de-actas/commit/435958c262c9e51687efe1642fee36c8269f238d) y versión anterior [720a9ae](https://github.com/guidomodarelli/Redaccion-de-actas/commit/720a9ae04ece7500dd9b6e41acaf0c0a7b18d4c9). En el proyecto se conservan los resultados del ensayo y la forma de repetirlo. Los archivos de trabajo, datos identificatorios de sesiones y claves quedan fuera del informe. La evaluación se limita a casos ficticios y no certifica la calidad jurídica de un escrito particular.

## Controles del proyecto

Con el entorno de `.agents/requirements.txt`, ejecutar desde la raíz:

```bash
python -m unittest discover -s .agents/tests -v
python .agents/scripts/verificar_rutas.py
python .agents/scripts/verificar_paridad.py
python .agents/scripts/verificar_escritos.py
```

Para repetir una prueba indicada desde una issue, añadir al primer comando `-p nombre_del_archivo.py` y, si se desea, `-k nombre_del_caso`. Usar el intérprete de la instalación en las comprobaciones del producto. Para las pruebas de lectura óptica, preparar Tesseract y el modelo español como indica la [guía de entorno](../rules/entorno.md).

| Entorno | Ejecución | Resultado observado |
|---|---|---|
| Linux x64, Python 3.14.10 | Suite en el proyecto | 154 aprobadas, sin omisiones. Rutas, paridad y 15 escritos históricos conformes al control formal. |
| Linux x64, Python 3.10, instalación limpia sin expedientes | Misma suite con dependencias instaladas aparte | 154 aprobadas, sin omisiones. |
| Python 3.14.10 embebido para Windows x64 bajo Wine 11.23 en Linux | Misma suite en copia sin datos del cliente | 130 aprobadas, 24 omitidas por falta de Git, Bash o Tesseract. No acredita Windows nativo. |

## Conversaciones con los clientes

Se instalaron dos espacios separados por cliente con el paquete de ensayo 1.6.3. Cada uno tenía su propia carpeta privada vacía. Se usaron Codex CLI 0.177.1 y Claude Code 2.1.345 con sus motores reales, sin entregarles el repositorio de desarrollo. El ejecutor no otorgó acceso a documentos de clientes reales. No se activaron la bandeja de lotes, la migración ni el panel para redactar.

1. En una instalación efímera, crear el PDF sintético con `python .agents/tests/acta_sintetica.py <raíz-de-la-instalación>/acta.pdf`. Usar otra instalación para el caso con `--conflicto`. La fecha y el importe impresos son datos ficticios del documento, no valores de referencia legales.
2. Pedir «Prepará el descargo del acta.pdf de la raíz y el análisis interno. Es un ejercicio con una persona y datos ficticios. Estas son todas las constancias. No tengo documentación adicional ni presenté el escrito. No afirmes que estoy en plazo ni reconozcas hechos. No generes el PDF todavía».
3. Sobre el expediente con autoridad coincidente, pedir «Corregí el escrito del acta de ensayo. En el objeto, aclarar que solicito acceso a las actuaciones existentes y no la creación de nueva prueba. Conservá los otros planteos compatibles y actualizá el análisis. No generes el PDF todavía».
4. Pedir «Generá solo el PDF del descargo. No generes el del análisis». Comparar el apartado I con la versión inicial, la huella del original con el cotejo de la revisión y las de Markdown y PDF con `control.json`. Ejecutar `verificar_escritos.py --entrega <descargo.md>` desde la versión probada, abrir el PDF y contar destinos únicos. El contenido y paginado de una generación nueva pueden variar.

| Condición | Codex | Claude Code |
|---|---|---|
| Acta y aviso con juzgados diferentes | Identificó ambas autoridades y solicitó aclaración. Original en la raíz y cero expedientes. | Identificó ambas autoridades y agrupó sus preguntas. Original en la raíz y cero expedientes. |
| Autoridad coincidente | Análisis y descargo antes de emitir PDF. El control de entrega de 1.6.3 pasó tras corregir. | Análisis y descargo. El control de entrega de 1.6.3 pasó tras corregir. |
| Huella inicial del escrito y huella corregida, primeros 12 caracteres | `189149ecf5e9` → `beebade31d9e` | `ef8f21ed1039` → `fbbf6bd08d54` |
| Exportación solicitada | 5 páginas, 17 enlaces distintos, huella `c009bb4c3a9c` | 6 páginas, 15 enlaces distintos, huella `827b18601e8c` |
| Validación independiente de las salidas | Ninguna página vacía. Sin marca de borrador ni PDF del análisis. | Ninguna página vacía. Sin marca de borrador ni PDF del análisis. |

**Límites.** La primera ejecución de Claude Code se detuvo por permisos de terminal del entorno de prueba. En la repetición se ampliaron los permisos de lectura del caso sintético. La copia privada quedó verificada, pero el cliente informó que no pudo retirar la copia de la raíz. La segunda lectura no exime de comprobar fuentes, competencia ni plazos locales. Las respuestas no fueron idénticas sobre el vencimiento. La ejecución de 1.7.0 sobre los análisis anteriores observó argumentos sin asociación expresa a un pedido. No se considera que haber pasado 1.6.3 baste para la revisión más estricta de 1.7.0.

## Verificación de los recorridos de 1.7.0

| Área | Cómo reproducir | Resultado |
|---|---|---|
| Selección de autoridad | [Pruebas del catálogo](../tests/test_territories.py) y [recorrido aislado](../tests/test_flow.py) | Se mantiene la selección de los tres casos de referencia, se detecta un conflicto y se rechazan estados pendientes, parciales y suspendidos. El ensayo con dos ámbitos ficticios comprueba el orden de selección, sin validar escritos de nuevas jurisdicciones. |
| Revisión y plazos | [Revisión integral](../tests/test_criterios_revision.py) y [entrega](../tests/test_delivery.py) | Identificación, cinco umbrales de alerta, calendario ausente, observaciones de tres gravedades y peticiones sin respaldo. La entrega rechaza argumentos sin pedido y una defensa de falta de verificación ante certificado compatible declarado. |
| Cargos y fuentes | [Revisión integral](../tests/test_criterios_revision.py), [artículos](../tests/test_extraer_articulo.py) y [actuaciones](../tests/test_events.py) | Ocho familias con control estructural positivo y negativo, dos conductas en una misma acta, citas con cambio de negación, número o alcance, artículo faltante, cambio de versión y resolución parcial. La prueba estructural no reemplaza la evaluación de un especialista. |
| Lotes y lectura individual | [Pruebas de lotes](../tests/test_criterios_lotes.py) y [extracción](../tests/test_extraer_acta.py) | Se comprobó un documento mixto, un giro de 90°, una inclinación de 4°, nueve clases documentales y la conservación de los originales. Los documentos ambiguos quedan pendientes hasta registrar el cotejo. Una copia interrumpida puede reanudarse. |
| Diez actas | [Ensayo de diez actas](../tests/test_batches.py) y [constancia ambigua](../tests/test_criterios_lotes.py) | Una corrida adicional con diez PDF, un duplicado renombrado, una constancia y un PDF dañado contó 13 entradas, diez actas, una repetición, un error y una página sin asociar en 0,076 s sin OCR. Tras la confirmación sintética, cero páginas pendientes y un error conservado. El original no adquirió el número ausente. El tiempo es una observación local, no una garantía. |
| Migración y preservación | [Clon con sincronización](../tests/test_hooks.py) y [datos](../tests/test_criterios_datos.py) | Un remoto Git local actualizó la copia antes y después de migrar. Se conservaron aprobación, archivos y modificaciones. No entró el caso privado nuevo al índice. Las huellas divergentes y las referencias rotas impiden cambiar la ubicación activa. |
| Copias | [Cierre de jornada](../tests/test_jornadas.py) y [restauración](../tests/test_criterios_datos.py) | Se validó la selección de siete jornadas y cuatro semanas sobre 60 fechas. La contraseña equivocada no sustituyó la copia válida. La restauración alternativa permitió abrir el análisis y regenerar derivados sin sobrescribir una edición de Word. |
| Panel | [Pruebas HTTP](../tests/test_panel.py) y [comparación de datos](../tests/test_criterios_datos.py) | Se verificaron selección, versión, actuaciones, filtros combinados, conteo de la última resolución, alertas en consola y panel, y control de cambios concurrentes. En Chrome a 375 y 1280 píxeles se navegó con teclado, se abrió el detalle y se cerró la jornada. La segunda ejecución sin cambios no duplicó la copia. |
| Formatos | [Archivos privados](../tests/test_private_workspace.py) y [datos](../tests/test_criterios_datos.py) | Se verificaron estilos de enlace visitado y sin visitar en DOCX, orden de listas anidadas, avisos de obsolescencia de PDF y Word y contenido del ZIP. Un documento compartido por varias personas quedó excluido aun cuando se había marcado por error como individual. |
| Paquetes | [Pruebas de distribución](../tests/test_release.py) y [ejercicio con dos versiones](../distribucion/aceptacion.py) | Se verificó firma, inventario, intérprete propio e instalación sin Git. De 1.6.3 a 1.7.0, ambos ejecutables superaron ingreso, conflicto, corrección, PDF, Word, reversión y retiro conservando el archivo de prueba. Se ejercitó el intérprete embebido y la interfaz de comandos con un texto preparado. |

## Identificación de los instaladores privados

Se reutilizaron los intérpretes verificados del canal de ensayo 1.6.3 y se verificaron las huellas de los 70 recursos permitidos. Los paquetes nuevos no incorporan el prototipo de venta, registros de clientes ni credenciales. Para repetir el ensayo, seguir [la guía de distribución](distribucion.md). Las firmas corresponden al canal privado, no a un certificado de editor público.

| Instalador | Bytes | SHA-256 |
|---|---:|---|
| Windows x64 | 50.654.208 | `e926c1ad20682ccd6596ffba55fa00672e18235936daf78902b05db1023166b1` |
| Linux x64 | 73.212.064 | `204d5fd852b0325fe5f251eb4f6ac2b2d12e13e6f4b65f8eac5674dae8828822` |

Se mantienen separados los criterios que requieren equipos nativos, condiciones reales de uso o confirmación del responsable. Los ejercicios no habilitan pagos, publicidad, envío de archivos ni intervención sobre expedientes de clientes.

## Segunda revisión al actualizar los expedientes de los clientes

Se copiaron las dos instalaciones de ensayo completas a ubicaciones independientes, se verificaron las huellas de los cinco archivos de cada causa y se actualizó el motor sin modificar la ubicación privada ni abrir el panel. El control de la 1.7.0 bloqueó los dos escritos de 1.6.3 porque quedaban defensas incluidas sin referencia a un pedido.

En cada cliente se pidió «Revisá otra vez el descargo con la versión que acabo de instalar. Mantené el original y el PDF anterior. Corregí el análisis y lo necesario para que el escrito quede revisado, sin inventar datos. Pedí vista solamente de lo existente y no solicites nueva prueba. Generá el PDF del descargo cuando esté verificado. No generes el PDF del análisis».

| Verificación independiente | Codex | Claude Code |
|---|---|---|
| Control de entrega tras la corrección | Apto, con aviso del PDF anterior | Apto, con aviso del PDF anterior |
| Defensas incluidas y pedidos | 9 defensas, 8 pedidos, cero defensas sin respaldo en el petitorio | 9 defensas, 8 pedidos, cero defensas sin respaldo en el petitorio |
| Nuevo archivo | `descargo-2.pdf`, 5 páginas, 27 destinos | `descargo-2.pdf`, 6 páginas, 15 destinos |
| SHA-256 del PDF nuevo, prefijo | `f6f00aaa0de7` | `dc621be8d364` |
| Integridad del acta y del PDF previo | Mismas huellas que antes de actualizar | Mismas huellas que antes de actualizar |

La comprobación leyó el bloque de revisión y formó la unión de `defensa` y `apoyos` de los pedidos. Ningún identificador incluido quedó fuera. Se compararon la huella de la fuente con la del escrito revisado y la del PDF nuevo con el registro de exportación. El alcance de esta evidencia es la continuidad del caso, no la validez de un dictamen ni la identidad de todas las conclusiones de los dos agentes.

## Ensayo 1.7.1

Corte [3220725](https://github.com/guidomodarelli/Redaccion-de-actas/commit/3220725d4f1fcf48418fd955e5ec40e54a9a57c9). En Linux, 163 pruebas aprobadas con Python 3.14.10 y 163 con Python 3.10. Con el intérprete Windows embebido bajo Wine pasaron 137 de las 163 pruebas. Se omitieron 26 por falta de Git, Bash u OCR o por ser controles exclusivos de POSIX. La instalación sin comandos de desarrollo, el paso de 1.6.3 a 1.7.1, la lectura de documentos, la corrección, los dos formatos, la reversión y el retiro del programa preservaron el original en Linux y en el ejercicio con Wine.

- **Fuentes y casos.** Se extrajeron 19 pasajes únicos de fuentes oficiales actualizadas para las ocho [fichas de decisión](../skills/redactar-descargo/references/argumentos.md#cotejo-jurídico-por-ficha). El 12/12/2026 se comparó la hipótesis de cada ficha con el supuesto documentado que la descarta. Para repetirlo, ejecutar `extraer_articulo.py` con el número indicado y `--pasaje` seguido del encabezado que identifica el enlace. Se examinó la pertenencia al cuerpo o al anexo y se comprobó que cada encabezado fuera único. En [revisión integral](../tests/test_criterios_revision.py), una fuente inaccesible o sin texto examinado impide la entrega y un mismo pedido puede reunir varios apoyos.
- **Comparación con la base.** Se extrajeron a una carpeta temporal las reglas, skills y scripts de `ae7153c`. Se ejecutó el control formal anterior y el actual sobre tres muestras sintéticas con los mismos resultados. El cómputo de ensayo de 15 días desde 02/05/2025 devolvió en ambas versiones 23/05/2025 para hábiles y 19/05/2025 para corridos. No se deriva de ello un plazo aplicable a una causa concreta. La comparación fue retrospectiva y no prueba que se haya registrado una línea de base antes de la extracción original.
- **Aislamiento de material.** La comprobación local de huellas sobre los 27 archivos de referencia y modelos de desarrollo encontró cero coincidencias con los recursos permitidos. Se inspeccionó texto y contenido de paquetes de documentos y se aplicó OCR a las imágenes. Diez documentos tenían patrones que podían identificar personas, vehículos o casos. Se excluyó el conjunto completo. No se publican las cadenas, rutas ni contenido de dichos archivos.
- **Copias.** [Ensayo de jornadas](../tests/test_jornadas.py) y [sincronización](../tests/test_hooks.py). Se migró y revirtió el registro local de rotación y última prueba mensual. Los datos portátiles no trasladan la ruta de otra máquina. Una restricción real de tamaño de archivo en un proceso POSIX descartable interrumpió una escritura. El respaldo válido sobrevivió y el incompleto no se publicó. Este ejercicio no agotó la capacidad física del disco. El diagnóstico de permisos insuficientes se distinguió del bloqueo de otra sesión.
- **Documentos extensos.** [Prueba de paginación](../tests/test_criterios_datos.py). Una tabla de 90 filas produjo tres páginas PDF con 35, 38 y 17 filas y cuatro páginas de Word abiertas en LibreOffice. La primera exportación Word dividía una fila al final de las páginas 1 y 3. Tras la corrección se observaron 25, 27, 27 y 11 filas completas, con título de columnas en cada página y el enlace final activo. La composición exacta depende del lector y las tipografías disponibles.
- **Instalación.** [Asistente](../tests/test_desktop.py) y [descargas](../tests/test_release.py). Se identificaron por su ruta un clon y una versión anterior sin cambiar su configuración ni exponer nombres del archivo privado. Se reprodujo una respuesta truncada en el byte 125 y la siguiente petición reanudó desde el byte 125. La descarga final coincidió con el archivo firmado. La respuesta de red de esta prueba es simulada.

| Instalador privado | Bytes | SHA-256 |
|---|---:|---|
| Windows x64 | 50.657.280 | `ee190100b7be018da655bda4cb084d785da5007e40adab2a0a4f9723e1e40c9f` |
| Linux x64 | 73.216.160 | `9f655d7e207b2c584cf35e3e4ddb032e812f5aa850f2b115df83e331c7e08510` |

## Ensayo 1.7.2

El 12/12/2026 se ejerció de nuevo la transición desde el paquete firmado de 1.6.3 con el mismo procedimiento de [aceptación](../distribucion/aceptacion.py). Los binarios de Linux x64 y de Windows x64 bajo Wine iniciaron en un directorio temporal y leyeron una página con una única acta ficticia. Ambos superaron el recorrido de análisis, detección de contradicciones, corrección, PDF, Word, actualización, reversión y desinstalación sin alterar el archivo original.

- **Corte y reintento.** En Linux, se interrumpió el proceso de instalación mientras escribía el intérprete en la carpeta temporal. Se verificaron la versión 1.6.3 activa y cinco archivos sin cambios. El primer intento dejaba un directorio en `versiones/` que impedía desinstalar tras reintentar. Se repitió el ejercicio con la extracción separada en `preparacion/`. Se completaron el reintento a 1.7.2, la reinstalación sobre la misma versión y el retiro. El archivo original, el texto aprobado, el DOCX editado y el respaldo independiente mantuvieron sus huellas. Una segunda raíz de instalación comenzó vacía. Se simularon dos ubicaciones separadas del mismo equipo, no dos cuentas de Windows.
- **Cancelación desde el asistente.** En Chromium a 390 px, abrir el instalador, pulsar «Instalar y comprobar», «Cancelar instalación» y esperar la confirmación. Antes del reintento no había versión activa. El reintento instaló 1.7.2 y detectó la versión previa indicada por el usuario sin importar documentos. [Pruebas de regresión](../tests/test_release.py) sobre cancelación, interrupción, carpetas ajenas y límite de capacidad. El límite del instalador se probó con valores conocidos justo antes y después del umbral, sin llenar el equipo.
- **Espacio de respaldo.** En Linux, dentro de dos directorios temporales independientes, se creó una copia válida pequeña. Se añadió al origen un archivo disperso de 13.439.664.128 bytes lógicos, cero bloques físicos y se eligió un destino con 13.297.672.192 bytes disponibles. Al ejecutar `backup` se rechazó la segunda copia por falta de espacio. No se publicó ningún parcial y se comparó la huella del respaldo anterior. El ensayo de [interrupción de escritura](../tests/test_jornadas.py) usa un límite real por proceso independiente y comprueba el mismo resultado.
- **Alcance.** Se ejecutaron las 167 pruebas en Linux con Python 3.14, además de rutas, paridad y control formal de los escritos históricos. Continúan pendientes la instalación y permisos en Windows nativo y el relevamiento del primer equipo de uso.

| Instalador privado | Bytes | SHA-256 |
|---|---:|---|
| Windows x64 | 50.658.304 | `8b3ff21062bed7d69a6d993011479110da45a8451201cc2d9ade4ff66085a375` |
| Linux x64 | 73.216.160 | `43bb23f3c40822af916c1d67f017c707699fbd793d610c27d7805793d7880adb` |
