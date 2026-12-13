# Datos privados y recuperación

## Para la persona que trabaja por chat

Adjuntá un acta o dejala en la raíz. Podés pedir «Solo analizá», «Prepará el descargo», «Corregí el escrito» o «Generá el PDF». Si faltan datos indispensables recibirás las preguntas juntas. El análisis es interno. Un archivo rotulado como borrador necesita revisión. La aprobación del escrito no registra su presentación.

Trabajá en la conversación de Claude Code o Codex. Podés pedir «Mostrame las actas urgentes», «¿Qué falta para presentar esta?», «Registrá esta resolución» o «¿Cómo terminaron los casos de velocidad este año?». El agente te muestra los resultados y conserva por separado el análisis interno y el escrito. Para preparar el proyecto o comprobar una actualización, pedilo en el mismo chat.

## Procedimiento interno para los dos agentes

Ejecutar `.agents/scripts/asistente.py` con el intérprete de la instalación. El cliente pide las acciones en lenguaje natural. Mostrar los datos imprescindibles y la próxima acción de cada acta, sin volcar el JSON técnico. Si hay más de una coincidencia, agrupar en una pregunta los datos necesarios para identificar el expediente antes de escribir.

- `casos` devuelve hasta 25 filas ordenadas por alerta y próxima fecha. Filtrar con `--buscar`, `--persona`, `--juzgado`, `--acta`, `--cargo`, `--estado`, `--resultado`, `--desde` y `--hasta` (fecha del hecho en formato AAAA-MM-DD), `--pendientes sí`, `--alertas` y `--umbral`. Seguir `pagina_siguiente` con `--pagina` si el pedido requiere todos los resultados. Distinguir un listado vacío de una unidad inaccesible y de una fecha incierta. Si se pide la agenda de activos usar también `estado_casos.py`.
- `detalle <caso>` usa el campo `caso` del listado. Consultar originales y fuentes únicamente si la solicitud lo necesita. Separar lo pendiente de revisión, lo aprobado y lo presentado. Antes de exportar o preparar paquetes conservar la versión y pasarla como `--version <version>`. Si cambió, volver a leer y comprobar la selección. Usar las skills de revisión y salida para conservar la autorización de cada formato. Para actuaciones seguir `analizar-resolucion`.
- `estadisticas` admite los mismos filtros salvo la página. Informar el total de casos, la última resolución por expediente, los parciales y los pendientes. Separar el conteo de planteos del de expedientes. Para identificar los casos de una cifra repetir los filtros en `casos`. No pronosticar éxito ni atribuir causalidad.

## Copias y restauración

En un equipo compartido, usá una cuenta del sistema por persona. Al instalar, migrar o restaurar se crean carpetas privadas. En Linux la aplicación pide el modo `0700` para cada nueva raíz de datos y comprueba el resultado. El proyecto ZIP guarda la configuración en `~/.multitas/configuracion.json` y por defecto los documentos en `~/.multitas/datos`. Las versiones del ZIP del mismo usuario comparten ese espacio. No importa expedientes de otras instalaciones automáticamente. No modifica los permisos del clon ni de las ubicaciones externas elegidas anteriormente. Si compartiste una de esas ubicaciones, revisá sus permisos antes de guardar documentos. En Windows queda pendiente verificar el aislamiento en dos cuentas del equipo piloto.

1. Al terminar la jornada pedí «Cerrá la jornada con respaldo». Usá una carpeta privada existente en otra unidad. La persona que custodia las copias ingresa su contraseña **solo en el equipo** y la conserva en un gestor independiente. La aplicación no almacena la contraseña. Acordá con el cliente quién es titular y quién puede reemplazarlo.
2. El cierre compara el inventario SHA-256 y cifra solo si hay cambios. Conserva el último cierre de siete jornadas distintas y el último de cuatro semanas anteriores, sin duplicar una copia para dos períodos. La rotación solo retira archivos propios identificados por nombre y huella después de verificar el nuevo respaldo. Las copias manuales quedan fuera de la rotación. En el primer cierre de cada mes se restaura una copia en un directorio temporal y se coteja el inventario aunque no haya cambios. Sin ejecutar el cierre no hay actividad en segundo plano.
3. Pedí restaurar una copia con una carpeta de destino nueva. La operación comprueba la autenticidad y las huellas antes de publicar la carpeta. Abrí un original y su análisis, verificá las referencias compartidas y regenerá un derivado de prueba. Compará los resultados antes de cambiar de ubicación. Ante daño o contraseña incorrecta, conservá el original y probá la copia anterior.
4. En una máquina nueva, abrir una copia del proyecto y pedir su preparación. Restaurar en una carpeta nueva. Verificar los documentos y pedir confirmación para trabajar con la copia recuperada. En el proyecto ZIP ejecutar `usar-restauracion <ruta-absoluta> --confirmado` solo tras esa confirmación. La operación coteja otra vez las huellas antes de cambiar la ubicación, incluso si está desconectada la unidad original. Si no hay acceso a los datos anteriores, usar el intérprete ya preparado para restaurar sin crear de nuevo la ubicación ausente. Conservar el respaldo independiente. La consulta por chat informa los últimos eventos registrados para la ubicación actual.

## Operación local y transición del clon

Los comandos internos de mantenimiento requieren el intérprete de la instalación y `.agents/scripts/asistente.py`. Para las operaciones con contraseña usar una terminal privada bajo control de la persona. Nunca solicitar la clave en la conversación, pasarla por argumento o variable ni capturarla desde una terminal controlada por el agente.

| Acción | Comando |
|---|---|
| Ver ruta activa o estimar el volumen | `ubicacion` o `simular` |
| Verificar estados históricos sin cambios | `.agents/scripts/estado_casos.py --vista-previa` |
| Cerrar jornada y aplicar la política aprobada | `cerrar-jornada <carpeta-privada>` |
| Copiar sin cambiar la ubicación | `respaldar <archivo-nuevo>` |
| Recuperar sin sustituir archivos | `restaurar <respaldo> <carpeta-nueva>` |
| Migrar voluntariamente | `migrar <respaldo-nuevo> <carpeta-nueva>` |
| Volver a la raíz previa si no hubo cambios | `revertir` |

La migración compara nombres, tamaños y SHA-256 de originales, derivados, documentos compartidos, controles privados, evidencia y bandeja. Detener ediciones externas antes de empezar. Se requieren permisos de lectura, escritura, espacio temporal y un sistema de archivos compatible con enlaces físicos. Ante un corte, reanudar con los mismos destinos. Si la fuente cambió, conservar los dos árboles y conciliar el inventario antes de volver a intentarlo. Un respaldo cifrado incluye documentos privados, incluso derivados ignorados por Git. No incorpora la configuración del programa ni credenciales de proveedores.

Solo en el repositorio de desarrollo, la configuración del clon queda en `.privado/configuracion.json`. La instalación anterior sigue leyendo su raíz si no se realizó una migración. Los hooks de desarrollo continúan operando sobre el clon. Los archivos externos nuevos quedan fuera de Git. El cambio de ubicación conserva la copia anterior y **no elimina commits, clones ni copias históricas**. Revisar accesos y políticas de conservación con el titular. La distribución usa un inventario separado. Cualquier saneamiento de historial o eliminación de originales requiere una decisión independiente.
