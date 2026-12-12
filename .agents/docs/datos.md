# Datos privados y recuperación

## Para la persona que trabaja por chat

Adjuntá un acta o dejala en la raíz. Podés pedir «Solo analizá», «Prepará el descargo», «Corregí el escrito» o «Generá el PDF». Si faltan datos indispensables recibirás las preguntas juntas. El análisis es interno. Un archivo rotulado como borrador necesita revisión. La aprobación del escrito no registra su presentación.

El panel es opcional. Pedí «Abrí el panel» o usá el acceso del asistente. Buscá por persona, acta o juzgado, y filtrá estado, infracción, fechas y pendientes. En el detalle podés consultar los originales, revisar controles, descargar PDF o Word, preparar un ZIP con adjuntos individuales habilitados y registrar actuaciones. Para incorporar una resolución con sus argumentos también podés adjuntarla al chat. Los resultados agregados describen únicamente los casos filtrados y la última resolución por expediente.

## Copias y restauración

1. En el panel abrí «Respaldar o restaurar el archivo». Usá la ruta de un archivo **nuevo** en otra unidad privada. Ingresá la contraseña en tu equipo y conservála en un gestor independiente. Nadie puede reconstruirla desde la copia. No la compartas en el chat.
2. Acordá frecuencia, responsable y retención según el volumen del trabajo. Como punto de partida, realizar una copia al terminar cada jornada con cambios, conservar las últimas siete y cuatro cierres semanales y probar mensualmente la restauración. La herramienta no elimina copias automáticamente.
3. Elegí «Restaurar» con una carpeta de destino nueva. La operación comprueba la autenticidad y las huellas antes de publicar la carpeta. Abrí un original y su análisis, verificá las referencias compartidas y regenerá un derivado de prueba. Compará los resultados antes de cambiar de ubicación. Ante daño o contraseña incorrecta, conservá el original y probá la copia anterior.
4. En una máquina nueva, instalar primero el programa por usuario. Restaurar a una carpeta vacía nueva y seleccionar los datos recuperados desde la instalación. Conservar el respaldo independiente. El panel informa los últimos eventos registrados para la ubicación actual.

## Operación local y transición del clon

Los comandos de mantenimiento usan el intérprete de la instalación y `.agents/scripts/asistente.py`. Abrir `panel` en el navegador del equipo. Las operaciones interactivas de respaldo y migración por terminal requieren que la persona escriba la contraseña localmente. Nunca pasarla como argumento, variable o mensaje. El panel escucha solo en la interfaz local y cada inicio establece una sesión nueva. No reenviar enlaces ni abrir el puerto a la red.

| Acción | Comando |
|---|---|
| Ver ruta activa o estimar el volumen | `ubicacion` o `simular` |
| Verificar estados históricos sin cambios | `.agents/scripts/estado_casos.py --vista-previa` |
| Copiar sin cambiar la ubicación | `respaldar <archivo-nuevo>` |
| Recuperar sin sustituir archivos | `restaurar <respaldo> <carpeta-nueva>` |
| Migrar voluntariamente | `migrar <respaldo-nuevo> <carpeta-nueva>` |
| Volver a la raíz previa si no hubo cambios | `revertir` |

La migración compara nombres, tamaños y SHA-256 de originales, derivados, documentos compartidos, controles privados, evidencia y bandeja. Detener ediciones externas antes de empezar. Se requieren permisos de lectura, escritura, espacio temporal y un sistema de archivos compatible con enlaces físicos. Ante un corte, reanudar con los mismos destinos. Si la fuente cambió, conservar los dos árboles y conciliar el inventario antes de volver a intentarlo. Un respaldo cifrado incluye documentos privados, incluso derivados ignorados por Git. No incorpora la configuración del programa ni credenciales de proveedores.

La configuración del clon queda en `.privado/configuracion.json`. La instalación anterior sigue leyendo su raíz si no se realizó una migración. Los hooks de desarrollo continúan operando sobre el clon. Los archivos externos nuevos quedan fuera de Git. El cambio de ubicación conserva la copia anterior y **no elimina commits, clones ni copias históricas**. Revisar accesos y políticas de conservación con el titular. La distribución usa un inventario separado. Cualquier saneamiento de historial o eliminación de originales requiere una decisión independiente.
