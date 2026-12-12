> Registro histórico de la entrega 1.x. Para el ZIP vigente consultar [distribución](distribucion.md) y [piloto](piloto.md).

# Línea A · evidencia de ensayo del 12 de diciembre de 2026

La épica #14 agrupa seis entregas del programa. Las pruebas se hicieron en Linux x64 con archivos sintéticos. Las comprobaciones Windows ejecutaron el binario y el intérprete de Windows con Wine 11.23. El piloto requiere todavía una computadora con Windows nativo. Este registro no habilita publicación de binarios ni migración de datos reales.

## Evidencia actual por criterio

El [registro de la serie 1.7](verificacion-1-7.md) distingue las conversaciones con los dos agentes, los ensayos del instalador y las pruebas de scripts en cada versión. La [guía del piloto](piloto.md) indica qué falta registrar en los equipos objetivo. La entrega manual quedó a cargo del titular, fuera de las seis entregas del programa.

## Qué se pudo reproducir

| Entrega | Prueba y resultado | Límite para el cierre |
|---|---|---|
| A1 · #6 | Las pruebas de módulos invierten el orden de dos ámbitos ficticios, rechazan recursos e identificadores inválidos y conservan tres casos de referencia bonaerenses. El paquete excluye señuelos privados, historial y configuraciones. | Para agregar otra jurisdicción seguir [la guía](modulos.md) y la línea B. PBA se conserva como compatible. |
| A2 · #2 | El borrador admite los tres pendientes de prueba y la entrega los rechaza. Se invalidan versiones editadas, diferencias de dominio o evidencia y peticiones sin respaldo. Se probaron fechas inválidas, cupón sin acuse, dos plazos distintos y bloqueo activo, desconocido y abandonado. | La segunda lectura es una tarea jurídica del agente. El control local por sí solo no dictamina si una defensa es correcta. |
| A3 · #3 | PDF sintético de diez actas, una copia renombrada y un PDF dañado. Se identificaron diez grupos, un duplicado y un error. La reanudación conservó la huella y una sola copia archivada. El ensayo de inventario y reanudación sin OCR tardó menos de un segundo en el equipo local. OCR español comprobado sobre una imagen girada. | El reconocimiento óptico requiere Tesseract. Cuando no esté disponible, revisar visualmente. |
| A4 · #4 | El extractor distingue dos artículos repetidos y detecta una negación diferente. Se controlaron vigencia, pedido descartado, constancia faltante y una resolución parcial con un punto omitido. Los enlaces de la Ley 13.927, Ley 15.402, Decreto 532/09 y Decreto Ley 8751/77 se actualizaron al comprobar que los anteriores devolvían 404. | Comprobar aplicabilidad y texto nuevamente por caso. Registrar observaciones incluso si perjudican la defensa. |
| A5 · #5 | Creación y restauración cifrada, rechazo de archivo alterado, cambios posteriores que impiden deshacer una migración, dos versiones de Word y PDF, ZIP de dos adjuntos y rechazo de un tercero. El panel se probó en Chrome a 375 y 1280 píxeles. Se abrió un DOCX con LibreOffice y se verificó el destino del enlace. | Pendientes Word nativo y validación de políticas de respaldo de cada cliente. |
| A6 · #7 | Ambos ejecutables instalaron una copia privada y procesaron un PDF sintético. Dos paquetes del mismo canal permitieron pasar de 1.6.0 a 1.6.2, volver y retirar la aplicación conservando los datos. Se rechazaron firma, archivo y contenido adicional alterados. Se probó descarga reanudada y arranque fallido. | Faltan firma del editor, equipos objetivo, prueba de permisos y acceso directo en Windows nativo y decisión de publicación. Ver [distribución](distribucion.md). |

## Pruebas de herramientas

- Suite de referencia de 122 pruebas en 1.6.2 con el Python de `.venv`, incluyendo la prueba de OCR cuando esté instalado el modelo. Ejecutar `python -m unittest discover -s .agents/tests -v` y los scripts de rutas, paridad y escritos. En un entorno base, las pruebas que necesitan módulos ausentes se identifican como omitidas. El proyecto conserva la validación de los escritos históricos. Con el intérprete embebido de Windows bajo Wine pasaron 100 pruebas y se omitieron 22 por no disponer de Git, Bash y OCR en esa instalación aislada. El acceso directo de Linux se creó y retiró en un perfil temporal. En el panel del instalador se verificaron el rechazo de una versión anterior por la vía de actualización normal y la preservación del original al desinstalar.
- En Codex CLI 0.177.1 se consultó `skills/list` del servidor local. En Claude Code 2.1.345 se consultó el control de inicialización del cliente. Ambos detectaron las siete skills en el clon y en el paquete sin Git. La comprobación inicial se limitó al descubrimiento y al flujo de scripts con una entrada editorial preparada. El registro actual documenta por separado las pruebas posteriores de conversación con datos sintéticos.
- `test_flow.py` prepara una instalación temporal aislada. `distribucion/aceptacion.py` ejecuta los comandos con el intérprete incluido y sin comandos de desarrollo en el PATH. Usa `tests/recorrido.py` para leer un PDF nuevo en la raíz, detectar una contradicción, resolverla, aprobar una versión, cambiarla, rechazar la revisión vencida, revisar otra vez y exportar sin pisar el PDF previo. Todo el material editorial es de prueba.
- Para reproducir en cada cliente de IA, abrir primero un espacio de ensayo vacío. Adjuntar el ejemplo por chat y repetir con el original en la raíz, sin panel. Pedir solo análisis, luego descargo, una corrección y PDF directo. Repetir con dos autoridades incompatibles. Verificar que las dudas se agrupen, que no se elija PBA por ubicación y que la consulta de PDF no se adelante a la aprobación. Registrar agente, versión y resultado sin incluir expedientes.
- En la consulta técnica de prueba, la tabla de verificaciones periódicas de 2026 aportó 1.142 filas. Se leyeron también las páginas de primitivas y autorizaciones, el listado periódico de 2025 y el PDF histórico de INTI. Los datos publicados y sus formatos cambian. El control extrae candidatos y exige verificar el documento individual, la competencia y los límites del registro.

## Correcciones del ensayo 1.6.3

Se agregaron cinco pruebas para listas anidadas y para recuperación y uso del panel de la versión activa. El ensayo del asistente en Chromium a 375 píxeles incluye recuperación con la unidad anterior desconectada. A 1280 píxeles se verificaron actualización, reapertura del panel y reversión con dos versiones firmadas. El verificador debe rechazar texto eliminado o desordenado incluso en una sublista.

## Custodia

El instalador, las actualizaciones, y las claves de prueba quedan fuera de Git. El registro de evidencia no contiene datos de clientes. Para el control de ingreso, soporte, privacidad y reversión consultar [datos y recuperación](datos.md) y [distribución](distribucion.md).
