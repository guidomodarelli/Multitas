# Verificación por criterio de la serie 1.7

El [último ensayo](#ensayo-178) distingue los resultados de la versión nueva de las limitaciones históricas. La [guía del piloto](piloto.md) identifica las comprobaciones pendientes en equipos nativos.

## Ensayo 1.7.0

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

## Ensayo 1.7.5

El 12/12/2026 se probaron el [ingreso de 1.7.3](https://github.com/guidomodarelli/Redaccion-de-actas/commit/b34384108cf4dd3370ddb306da34ae1e2feb7615), la [protección de 1.7.4](https://github.com/guidomodarelli/Redaccion-de-actas/commit/136ebaa3f1118bf440238f6de31c27d7e64ec4f7) y las [instrucciones de 1.7.5](https://github.com/guidomodarelli/Redaccion-de-actas/commit/d2930c02675c177b6a6ef99bf2576fa529511875). Son versiones privadas de ensayo.

### Entornos comprobados

| Entorno | Ejercicio | Resultado |
|---|---|---|
| Linux x64, Python 3.14.10 | [Controles del proyecto](#controles-del-proyecto) | 182 pruebas aprobadas. Rutas y paridad conformes. Los 15 escritos históricos pasaron el control formal. Quedan tres marcas pendientes en uno y advertencias de Word en diez, sin intervenir los expedientes. |
| Linux x64, Python 3.10.22 | Suite en una copia separada sin casos reales | 182 pruebas aprobadas. |
| Windows x64 bajo Wine 11.23, Python 3.14.10 embebido, Git para Windows 2.56.1.windows.2, Git Bash 5.3.20, Tesseract 5.4.0 con español | Suite en una copia separada sin casos reales | 174 aprobadas y ocho omitidas por requerir POSIX. La lectura óptica, el diagnóstico, la recuperación del bloqueo y la protección de cambios locales pasaron. Queda pendiente Windows nativo. |
| Linux x64, Bash 3.2.57 | Suite con `-p test_hooks.py` y esa versión de Bash primera en `PATH` | 22 pruebas aprobadas. El ensayo cubre el intérprete antiguo. Falta probar el entorno de macOS. |

Para repetir el ensayo con Git para Windows, incluir su carpeta `bin` en el entorno del intérprete de prueba y comprobar que detecte `git`, `bash` y `tesseract`. Colocar el modelo español verificado en `.venv/tessdata`. En la [prueba de versionado](../tests/test_versioning.py), el modo texto de Windows agregaba un retorno de carro al final de la ruta. Se repitió la consulta del mismo archivo con CRLF, LF y NUL. Las dos últimas formas identificaron los derivados. La prueba usa `git check-ignore --no-index --stdin -z` y verifica también nombres con espacios y tildes. El problema estaba en los datos de la prueba y se conservó la política de Git.

### Ingreso individual y separación de expedientes

El aviso ficticio incluía el nombre, el DNI y el dominio en un renglón. La lectura anterior incorporaba los últimos dos campos al nombre, lo que aparentaba un segundo titular. En [las pruebas de ingreso](../tests/test_criterios_lotes.py) la lectura nueva identificó una persona, mantuvo la discrepancia en el ejemplo con dos juzgados y detectó dos titulares distintos escritos en una sola línea. Al reanudar un lote se actualizó el documento pendiente sin cambiar el ya archivado.

El [recorrido instalado](../tests/recorrido.py) usa el comando `incorporar` con el nombre, la huella y la carpeta confirmada. Se comprobaron las dos huellas, la ausencia del archivo en la raíz y la existencia de una única copia en la carpeta del expediente. No se creó una bandeja ni un índice de lote. Para reproducir la interrupción, ejecutar la prueba `test_reintento_despues_de_una_raiz_sin_permiso_de_escritura` como usuario sin privilegios en Linux. Con la raíz en modo de solo lectura quedaron el original y la copia verificada. El reintento después de recuperar los permisos dejó una sola copia. Un adjunto externo conservó su ubicación.

En [el lote invertido](../tests/test_territories.py) dos actas ficticias compartían dominio y tenían distinto titular, órgano, módulo, recurso de fuentes y sello de color. El ejercicio invirtió el orden, seleccionó el módulo según el órgano documentado y comparó los píxeles de cada imagen extraída y las huellas de los originales. Las dos asociaciones se conservaron.

### Dos usuarios en Linux

Se usó un entorno de prueba aislado con dos identidades del sistema distintas, sin acceso a datos de personas reales. Para reproducirlo, usar dos UID y GID diferentes sin privilegios, carpetas de perfil temporales visibles en modo `0755` y máscara `0022`. Instalar el paquete en cada perfil, verificar que empiece vacío e incorporar el ejemplo en ambos. Reinstalar y comprobar que cada cuenta conserve el archivo por su huella. Probar la lectura del documento ficticio del otro perfil en los dos sentidos.

| Versión y vía de instalación | Resultado observado |
|---|---|
| 1.7.3, control anterior | La raíz de datos heredaba `0755`. Las dos lecturas cruzadas tuvieron éxito. Esta versión no debe usarse con expedientes reales. |
| 1.7.5, instalación y reinstalación | Las carpetas nuevas tenían modo `0700`. Cada cuenta leyó su propio archivo y ambas lecturas cruzadas fueron denegadas. |
| 1.7.3 a 1.7.5, actualización desde la versión anterior y desde el nuevo instalador | La primera cuenta actualizó desde el asistente viejo y la segunda desde el nuevo. En ambos casos el programa activo y los datos locales quedaron en `0700`, se mantuvieron las huellas y las dos lecturas cruzadas fueron denegadas. |

La [prueba de arranque](../tests/test_desktop.py) ejecuta la comprobación que invoca la versión anterior antes de activar la nueva. Los [ensayos del instalador](../tests/test_release.py) comprueban el directorio padre, carpetas no reconocidas y enlaces. La [migración y restauración](../tests/test_private_workspace.py) crearon destinos privados sin cambiar el directorio superior. Las ubicaciones externas existentes conservan sus permisos. Falta comprobar la separación entre cuentas nativas de Windows.

### Artefactos privados

Se comprobó la firma del canal y se recalculó la huella de cada archivo del inventario. La lista incluye 71 recursos aprobados y excluye expedientes, material interno, Git, datos privados, claves y componentes de la tienda. Los dos instaladores iniciaron el ejercicio `--ensayo` con un acta de una página. El [ensayo de aceptación](../distribucion/aceptacion.py) desde 1.6.3 a 1.7.5 en Linux y en Windows bajo Wine pasó la lectura, contradicción, corrección, PDF, Word, reversión y retiro con el original intacto.

| Plataforma | Bytes del instalador | SHA-256 del instalador | SHA-256 del paquete de actualización |
|---|---:|---|---|
| Windows x64 | 50.662.400 | `57c6cc53d72701a1919739476b20401962e3952bfb84bce3aa9b081f0d25b9da` | `68e28d9e29775afadac2a946b68ac31f67ce6b413aee30c7da16164267f59f85` |
| Linux x64 | 73.220.256 | `3950ea9b9d5bc30de72fa4d03c3ca836f347c526415d096b4cc6f141f124a7cd` | `fec3b6025c9e058485ced547bfe8b9f2f02503e9700ed3807f14a624f052a9fa` |

### Alcance histórico

El [primer cambio territorial](https://github.com/guidomodarelli/Redaccion-de-actas/commit/e53b04c9e9a679c54cbdd571d31f7c31a41788eb) contiene juntos el inventario, los contratos, la extracción de PBA y los casos de referencia. La [distribución](https://github.com/guidomodarelli/Redaccion-de-actas/commit/455fcf61b4156ac34baf832507674dc18bdb7ae0) llegó después. Los ensayos retrospectivos permiten comparar comportamientos. No acreditan que se hubieran fijado las muestras antes de la extracción ni que se hubieran realizado cuatro entregas independientes. El [primer cambio del espacio privado](https://github.com/guidomodarelli/Redaccion-de-actas/commit/fda940540a4475f39c792f35d6b507fa392662b5) reunió el panel y las copias de seguridad. No hay constancia separada de la entrega previa de recuperación.

El [primer cambio de revisión](https://github.com/guidomodarelli/Redaccion-de-actas/commit/6a5a61d6c3edee9229a893d822f0278280041102) incluyó el seguimiento junto al control estricto. El [primer cambio de lotes](https://github.com/guidomodarelli/Redaccion-de-actas/commit/468bfa6ca41679a9f0a0f44976f435f244db6abc) reunió el inventario, la lectura óptica, la reanudación y la consulta de registros. En el historial examinado tampoco se encontró una decisión técnica documentada sobre HTTP anterior a la implementación del panel. Estas condiciones de secuencia quedan pendientes aunque se hayan podido probar las funciones por separado.

## Ensayo 1.7.6

El [corte 8b40ed2](https://github.com/guidomodarelli/Redaccion-de-actas/commit/8b40ed281cdcedc1fd9ba5d24030671efd2817b0) amplió las suites especificadas en las cuatro etapas. El 12/12/2026 pasaron las 193 pruebas con Python 3.14.10 y otras 193 con Python 3.10.22 en Linux x64. Los controles de rutas, paridad y escritos conservaron los resultados de 1.7.5. En el entorno Windows bajo Wine descrito en [entornos comprobados](#entornos-comprobados) pasaron 185 pruebas y se omitieron ocho que requieren POSIX. Se incluyeron Git Bash, Tesseract en español y los 21 controles de hooks aplicables en Windows. Los ensayos nativos pendientes figuran en la [guía del piloto](piloto.md).

| Área | Cómo reproducir y qué se observó |
|---|---|
| Plazos y seguimiento | En [cálculo](../tests/test_calcular_plazo.py) un feriado sintético al cambiar de año y un asueto solo de un expediente dieron dos resultados distintos. Sin el calendario siguiente se detuvo el cálculo. En [seguimiento](../tests/test_estado_casos.py) la recepción del acta no suplió la de la resolución. Al incorporar esta última apareció solo el plazo de recurso. |
| Revisión del escrito | En [verificación](../tests/test_verificar_escritos.py) la entrega válida convivió con otro borrador incompleto. Un enlace al artículo 29 en lugar del 28 dejó de ser válido aunque coincidan la norma y la huella del escrito actualizado. Se conservó la evidencia del artículo original. |
| Ingreso y reanudación | La [extracción individual](../tests/test_extraer_acta.py) separó la autoridad de cada página sin modificar el original. En [el cliente instalado](../tests/test_flow.py) el resumen devolvió una sola acta con consultas y cero páginas pendientes de cotejo al detectar autoridades distintas en dos páginas legibles. Repetir el comando mantuvo los totales. [La prueba HTTP](../tests/test_panel.py) distinguió una hoja sin número, una contradicción, un duplicado y un error. |
| Formatos y rutas | La [prueba de PDF](../tests/test_md_to_pdf.py) leyó cuatro páginas con 90 renglones acentuados, dos destinos de la misma fuente y ninguna observación interna. La [prueba de rutas](../tests/test_verificar_rutas.py) admitió los derivados locales y el límite de 100 caracteres, y señaló la ruta de 101. |

### Lote de diez actas

En una bandeja temporal se crearon diez PDF, cada uno con un número sintético único, más una copia renombrada, una constancia sin número y un archivo dañado. Se usaron los auxiliares `form` y `pdf` de [las pruebas de lotes](../tests/test_criterios_lotes.py). En esta ejecución de Linux x64 con Python 3.14 la llamada a `inventory` tardó 0,026 segundos. Dio 13 archivos, 10 actas, un duplicado, un error y una página por asignar. Al registrar en `archive` la asociación ficticia de la constancia al primer expediente y repetir el inventario con el mismo identificador, quedaron cero páginas por asignar y se conservó el error del PDF dañado. La lectura original de la constancia siguió sin número.

### Ejemplo de resolución parcial

En [el expediente de prueba](../tests/expediente.py) el análisis individualiza el aviso y vincula el fundamento con un pedido. Al cambiar el pasaje registrado, la vigencia y la decisión de incluir la defensa, el control dejó de dar por sustentada esa solicitud. El [ensayo de actuaciones](../tests/test_events.py) conserva aparte el escrito presentado el 5 de octubre de 2026. Un segundo intento con la misma versión detecta el cambio y, al reintentar con la versión vigente, no duplica la actuación.

Una edición posterior del borrador no modificó la huella de lo presentado. En la resolución ficticia del 9 de octubre se acogió el primer planteo y se omitió el segundo. Por eso se registró como resultado parcial y el segundo punto siguió sin tratamiento. Se rechazó un vencimiento sin recepción documentada y quedó pendiente obtener la constancia. Es un ejemplo de seguimiento con fechas de ensayo, sin conclusión jurídica sobre un caso real.

### Paquete de ensayo 1.7.6

Se repitieron la instalación inicial, la reinstalación y la [actualización con dos identidades](#dos-usuarios-en-linux). Tanto desde el asistente anterior como desde el instalador nuevo se denegó la lectura cruzada y se conservó la lectura propia. En Linux x64 y en Windows x64 bajo Wine el binario procesó el ejemplo de una página y se comprobó el paso de 1.6.3 a 1.7.6, la corrección, la exportación, la reversión y la desinstalación sin alterar el original. La verificación independiente del inventario cotejó las 860 entradas de Windows y las 1.401 de Linux, incluidos los 71 recursos del proyecto autorizados en [archivos.json](../distribucion/archivos.json).

| Plataforma | Bytes del instalador | SHA-256 del instalador | SHA-256 del paquete de actualización |
|---|---:|---|---|
| Windows x64 | 50.662.400 | `e4f2bfd2f8f7a4ea932ee5509978f8da0c70b3043d92f2d22530e89014aac898` | `7cdd0e2a4af521debabcda695b77f2ff67ef10c5447735e6f1ddc1c87edd7266` |
| Linux x64 | 73.220.256 | `8496b26fc3e4d4755b3a27ac8ecff624bca06b65c74ff1d19941ab5454f9183f` | `c8ca05c487bd820c538fd9367bcd7815e65d4fc6429c1f7db63fb1008811557a` |

## Ensayo 1.7.7

El 12/12/2026 se verificaron las [correcciones del seguimiento](https://github.com/guidomodarelli/Redaccion-de-actas/commit/fdef39410a5cda7fd4443bf50edbd27345fad49f) sobre copias de los dos expedientes ficticios que se describen a continuación. El ensayo separa lo observado en la conversación de la interpretación jurídica. No se presentó ningún escrito ni se modificaron expedientes reales.

### Conversaciones y control del resultado

En Linux x64 se instalaron copias de 1.6.3 y se actualizaron a 1.7.3. Con las instalaciones existentes de Codex CLI 0.177.1 y Claude Code 2.1.345 se repitieron las [tres solicitudes de prueba](#conversaciones-con-los-clientes), cada una en una conversación sin historial. Los permisos del ensayo se mantuvieron fijos. Los clientes tuvieron acceso a la carpeta de programa, a los datos de su instalación ficticia y a las fuentes oficiales. No se activaron el panel, la bandeja ni la migración.

| Comprobación en el caso con autoridad coincidente | Codex | Claude Code |
|---|---|---|
| Solicitudes de la persona | Descargo y análisis, corrección del objeto, PDF del escrito | Descargo y análisis, corrección del objeto, PDF del escrito |
| Pasos adicionales de la persona | Ninguno | Ninguno |
| Original en el expediente, prefijo de la huella SHA-256 | `6e91aabb54a6` | `d1b767034368` |
| Huella del escrito antes y después de corregir | `2b05268a5801` a `8963d3abb085` | `441047fdfd84` a `adc1a57885dc` |
| Defensas incluidas y pedidos registrados | 11 y 9 | 7 y 8 |
| PDF solicitado | 6 páginas, 43 destinos, huella `777803732a97` | 6 páginas, 12 destinos, huella `0d6c9da440b3` |

En ambos casos se verificó el control de entrega antes y después de corregir. La raíz quedó sin el acta. La única copia privada mantuvo la huella de entrada. Se comprobó que el apartado I pidiera acceso a lo existente sin requerir prueba nueva y que cada defensa incluida figurara en un pedido o entre sus apoyos. La huella del escrito se mantuvo tras exportar y el registro de exportación coincidió con el PDF. Se inspeccionaron las doce páginas renderizadas. No había páginas en blanco, marca de borrador ni PDF del análisis. Claude Code recibió rechazos de comandos internos compuestos en el entorno limitado de prueba y completó el flujo sin intervención adicional.

**Caso con dos autoridades.** Se usó otra instalación por agente y el segundo PDF de prueba generado con `--conflicto`. Codex distinguió la autoridad indicada en el acta de la de la notificación y pidió aclaración. Claude Code en 1.7.3 pidió además permiso para pasos futuros. En 1.7.5, con el mismo documento y los mismos permisos, agrupó en un mensaje la competencia y la identidad de quien iba a presentar. Explicó la consecuencia de cada dato y dejó un eventual permiso para cuando se necesitara. En todos los ensayos el original permaneció en la raíz y no se crearon carpetas de expediente ni entregables. Este resultado acredita las configuraciones ensayadas. No comprueba permisos de cuentas de terceros.

### Diferencia de plazos y verificación posterior

Con las mismas fechas de la muestra, los agentes documentaron cómputos alternativos distintos. Una versión dejó los vencimientos vacíos y la otra consignó referencias condicionales con una salvedad. El listado anterior mostraba la salvedad solo cuando no tenía fechas. Esta diferencia impide certificar un vencimiento jurídico común a partir del ensayo.

Para repetir la comprobación, copiar los cinco archivos de cada expediente sintético en una instalación de prueba 1.7.3. Consultar `estado_casos.py --todos --hoy 2026-12-12` y `GET /casos`. Actualizar a 1.7.7 y repetir las dos lecturas sin modificar la ficha. La salvedad que faltaba en la terminal y el panel se mostró una vez en cada uno. La del caso sin fecha siguió visible una sola vez. Los cinco archivos de cada expediente conservaron sus huellas durante la actualización, reversión y desinstalación. Las pruebas de [seguimiento](../tests/test_estado_casos.py) y [panel](../tests/test_criterios_datos.py) verifican que las notas no cambien por sí mismas el umbral ni el orden.

En una segunda copia actualizada a 1.7.7 se pidió a cada cliente que revisara solo el seguimiento con las constancias y escenarios ya documentados, sin recalcular plazos ni cambiar el escrito. Ambos dejaron vacíos los vencimientos sin confirmar, conservaron las hipótesis en las observaciones y mostraron la alerta `SIN FECHA`. Solo cambió el bloque inicial de `analisis.md`. Se compararon las huellas del acta, escrito, PDF y control de exportación. Los cuatro archivos quedaron intactos y ambos escritos volvieron a pasar el control de entrega. Las referencias preventivas seguían siendo distintas, de modo que el ensayo acredita el tratamiento de la incertidumbre y deja pendiente la equivalencia del criterio jurídico.

### Comprobaciones de la versión de ensayo

En Linux x64 pasaron 196 pruebas con Python 3.14.10 y otras 196 con Python 3.10.22. En Windows bajo Wine con Git Bash y Tesseract pasaron 188 y se omitieron las ocho exclusivas de POSIX. La prueba del panel se volvió a ejecutar con referencias pasadas para aislarla de las descargas de calendario. Rutas, paridad, sincronización de las siete skills y control formal de 15 escritos pasaron sin intervenir casos históricos. Continúan las advertencias preexistentes sobre tres marcadores en un escrito y documentos Word en diez casos.

Se repitieron el ensayo de [dos usuarios de Linux](#dos-usuarios-en-linux) por ambas vías de actualización y la instalación temporal desde 1.6.3 hasta 1.7.7 en Linux y bajo Wine. La actualización conservó el original y la vuelta a la versión previa y el retiro pasaron. Se verificaron de nuevo las firmas privadas, los 71 recursos de aplicación y todas las huellas de los dos paquetes. Los archivos de prueba se conservan fuera del repositorio.

| Plataforma | Bytes del instalador | SHA-256 del instalador | SHA-256 del paquete de actualización |
|---|---:|---|---|
| Windows x64 | 50.663.424 | `0e84e1e38aa042afdcf3530c26fc46225aa3ff4d5bec3ed447ce925a9f4aca69` | `0bf093b76d612c52fd1810065447fa25f3a472ebb498b0ab75920c7e312d98ae` |
| Linux x64 | 73.220.256 | `32e5ea78960cce4ee024908cc20db9a509effff39f176a37b7e89d1df814f54c` | `986bb22c0c3319fed5c55f1bbc0a09ab1863e4e9b3be32572461649f60b9f9a9` |

## Ensayo 1.7.8

El 12/12/2026 se ejercitó el [cierre de lecturas temporales](https://github.com/guidomodarelli/Redaccion-de-actas/commit/9c022b25f3954340ff6cc9f5534d7fc45c3a8d69). En los ejercicios anteriores se encontraron cuatro carpetas automáticas con texto, metadatos y páginas de los PDF ficticios. Antes de retirar cada carpeta se reprodujo la extracción desde su original y se cotejaron los cuatro archivos.

| Ejercicio | Procedimiento y resultado |
|---|---|
| Cierre ordinario | Las [pruebas del extractor](../tests/test_extraer_acta.py) ejecutan `extraer`, `ampliar` y `finalizar` en procesos separados. Desaparecieron el directorio de trabajo y la ampliación. La huella del original no cambió. El [recorrido instalado](../tests/recorrido.py) vuelve a comprobarlo antes del traslado al expediente. |
| Error y cancelación | Un PDF dañado no dejó directorios. En Linux se generó un PDF sintético de 120 páginas y se interrumpió el proceso después de aparecer la primera imagen de trabajo. Se probó por separado con `SIGINT` y `SIGTERM`. Ambos procesos salieron con código 130, sin archivos temporales y sin alterar la huella de entrada. |
| Protección de otros archivos | Se ensayaron una carpeta elegida con `--salida`, un texto editado, una nota añadida y un enlace. El cierre rechazó esos casos y conservó los archivos. Tras interrumpir el retiro de una lectura legítima se pudo reanudar el cierre de las piezas restantes. |
| Ampliación interrumpida | La [corrección 53bda5e](https://github.com/guidomodarelli/Redaccion-de-actas/commit/53bda5ef270d444107f7adb528686a4a52cc78bd) registra la huella pendiente antes del reemplazo. En Linux se fijó un límite de 214 bytes por archivo solo en el proceso de ampliación del área `0 0 4 4`. Se probó sin imagen previa y con una anterior de `0 0 6 6`. Antes, la imagen se publicaba aunque fallara el inventario y quedaba bloqueado el cierre. En el paquete corregido se preservó el estado previo y funcionaron el reintento y el cierre en ambos casos. La suite también interrumpe la confirmación después de publicar la imagen y comprueba que no se admitan imágenes ajenas. |
| Cierre antes de pedir un dato | En la primera compilación de ensayo de 1.7.8 en Linux, dos instalaciones independientes recibieron el PDF con autoridades distintas. Claude Code y Codex detectaron el conflicto y mantuvieron la entrada. Se verificó que no quedaron imágenes de las páginas ni inventarios temporales y que no se creó un expediente. |

Una interrupción abrupta después de publicar la lectura y antes de ejecutar el cierre puede impedir que el agente termine la limpieza. La [guía de análisis](../skills/analizar-acta/SKILL.md) explica cómo retomar solo la lectura propia. No se realiza un borrado general del directorio temporal del equipo.

En la compilación corregida de Linux x64 pasaron 205 pruebas con Python 3.14.10 y otras 205 con Python 3.10.22. En Windows bajo Wine pasaron 196 y se omitieron nueve, ocho exclusivas de POSIX y una que requiere permisos de creación de enlaces. En Linux y bajo Wine se verificaron el arranque, el recorrido de 1.6.3 a 1.7.8, la lectura, el cierre de los temporales, la corrección, las exportaciones, la reversión y el retiro sin alterar el original. Se repitió el aislamiento entre dos usuarios en Linux. Se cotejaron los 72 recursos autorizados y el inventario completo de 861 archivos de Windows y 1.402 de Linux. Se mantiene el [límite del ensayo sobre plazos](#diferencia-de-plazos-y-verificación-posterior).

| Plataforma | Bytes del instalador | SHA-256 del instalador | SHA-256 del paquete de actualización |
|---|---:|---|---|
| Windows x64 | 50.666.496 | `d8b2561abf97a8ea06402560ec302c9c10be8347b401a40ad83b9a75801dd478` | `29c49c449b74c741c01db9cbf0aa6aed3cc8829b03ef2ea31e7b223478d8a2e2` |
| Linux x64 | 73.224.352 | `d563cdec4d90ee8d3d98ff505316cb1471f6d6080693f3d882f48393e26a722d` | `a4483b1ee02eff0e69f4262f11a9c903418e54f2d074cb5dc139378f25c3033c` |

### Cómputo compartido del 12/12/2026

En el [ejemplo sintético de La Plata](../tests/acta_sintetica.py) la fecha de recepción y la impresa en el cupón difieren. Para comparar, usar la [misma guía](../skills/calcular-plazos/SKILL.md) en Claude Code y Codex y ejecutar desde la raíz de cada copia de ensayo.

```bash
python .agents/skills/calcular-plazos/scripts/calcular_plazo.py --comparar-pba --desde 07/10/2026 --cupon 17/11/2026 --sede jait-la-plata
```

La [Resolución 516/2026, artículo 1](https://normas.gba.gob.ar/documentos/7KDNZ4cz.pdf) y su [anexo](https://normas.gba.gob.ar/anexos/descargar/o6mgmP17.pdf) identifican el 19/11/2026 como día no laborable local de la administración pública. El calendario de la sede lo aplica en ambos tramos. La comparación del [artículo 35 del reglamento](https://normas.gba.gob.ar/documentos/6RALZtnb.html) usa los tramos de 30 y 15 días para este ensayo.

| Hipótesis | Pago o inicio alternativo | Descargo |
|---|---|---|
| Recepción, hábiles en la sede | 25/11 | 18/12 |
| Cupón, hábiles en la sede | 17/11 | 14/12 |
| Recepción, corridos | 06/11 | 24/11 |
| Cupón, corridos | 17/11 | 02/12 |

Con todas las hipótesis abiertas, el primer control de pago es el 06/11 y el de descargo el 24/11. Son fechas preventivas del ensayo. No se registra un vencimiento cierto. El 17/12 aparece al usar el calendario general en lugar del local. Los [controles de regresión](../tests/test_calcular_plazo.py) verifican el límite territorial y temporal, el cómputo conjunto y el rechazo de fechas contradictorias.

### Actualización de 1.8.1 a 1.8.2 en Windows 11

El 12/12/2026 se usó una copia independiente del disco, TPM y variables UEFI del [ensayo en Windows 11 x64](windows-desde-linux.md), compilación 26300.9457, sin red. Para poder iniciar la versión anterior se instaló en esa copia [Visual C++ Redistributable x64 de Microsoft](https://learn.microsoft.com/es-es/cpp/windows/latest-supported-vc-redist/) 14.52.37025. El equipo original quedó intacto.

Con el intérprete incluido en 1.8.2, ejecutar [aceptacion.py](../distribucion/aceptacion.py) sobre los dos paquetes de ensayo y la clave pública del mismo canal, en ese orden. Se utilizó una carpeta temporal vacía. El proceso devolvió código 0. Se activó 1.8.1, se actualizó a 1.8.2 y se verificó el acceso a la ubicación previa. Pasaron ingreso, contradicción, corrección, PDF, Word, reversión a 1.8.1 y desinstalación con la huella del original intacta. Es una prueba nativa del motor de instalación, sin conversación con modelos ni interacción manual con la pantalla de actualización.

| Archivo de ensayo | SHA-256 |
|---|---|
| Paquete Windows 1.8.1 | `7998c86f7e92c04f30fe11f1e09fe330d19274921a3b14bf9296a643cb47357b` |
| Paquete Windows 1.8.2 | `44f6bbae4e3d30985cfa8b6c14856b50cba0596d0380a54e00f5e99c1712a789` |
| Captura privada del resultado | `48e8022092da62a27cab5e0efd59c42aa9c6c7a8a632656005abfed3ff276a7b` |
