# Entrega del proyecto por ZIP · versión 2.0.0

El único producto que se entrega es `Margen-2.0.0.zip`. Contiene una carpeta que se abre en Claude Code o Codex. El cliente escribe «Prepará todo lo necesario para empezar» y el agente prepara el entorno y comprueba el lector. Las instrucciones y los documentos se trabajan en el chat. La cuenta de IA y su consumo son independientes. Nunca enviar el clon del repositorio, una carpeta de trabajo, los expedientes ni las claves.

## Preparar una entrega privada

1. Revisar los orígenes y destinos autorizados en `.agents/distribucion/proyecto.json`. Cada huella corresponde al contenido UTF-8 con saltos de línea LF. Revisar individualmente los cambios de recursos antes de actualizar sus huellas. Las dependencias de `requisitos.txt` usan versiones y hashes fijados para Python 3.13. El proyecto no incluye binarios, instalador, servidor, interfaz de escritorio, configuración personal, hooks ni historial Git.
2. Desde la raíz ejecutar `python .agents/distribucion/proyecto.py <salida-nueva> <clave-externa>` con el entorno del proyecto. La clave Ed25519 de 32 bytes debe permanecer fuera del repositorio. Usar una clave independiente para ensayos. El constructor no reemplaza un ZIP existente. Registrar versión, commit, huella del ZIP y resultados de las pruebas. Verificar que el ZIP tenga una sola raíz y abrir **esa carpeta**, incluso al usar un explorador que oculta los nombres con punto.
3. El inventario firmado vincula la versión, el motor, los módulos y los recursos. La clave pública adjunta permite comprobar la coherencia interna. Para verificar la procedencia de la entrega, comunicar la huella SHA-256 del ZIP por un canal confiable independiente y compararla antes de abrirlo. La firma interna sola no acredita el origen de una descarga sustituida en su totalidad.
4. Repetir el [piloto](piloto.md) antes de anunciar compatibilidad. Probar primero con documentos ficticios. La preparación descarga uv verificado en una carpeta temporal y usa un Python administrado por usuario. Las dependencias quedan en `.venv`. No habilitar permisos globales ni modificar políticas para sortear un bloqueo.
5. El titular entrega manualmente el ZIP limpio. La generación no publica ni envía archivos. No usar claves de ensayo para presentar una entrega como comercialmente firmada.

## Actualización, recuperación y retiro

Descomprimir la versión nueva por separado. No sobrescribir una copia anterior con adjuntos o correcciones. Pedir la preparación en el nuevo chat. Se conservan la configuración por usuario y los datos fuera de la carpeta. Conservar la versión anterior para reabrirla si la preparación falla. Evitar editar un mismo expediente desde dos sesiones. Conservar todos los originales y detenerse si la ubicación configurada no está disponible. Nunca reponer una carpeta de datos ausente con una vacía.

Las copias anteriores con instalador y las de desarrollo son independientes. Para trasladar expedientes usar [copias y recuperación](datos.md) con autorización, sin mover ni sobrescribir los originales. Antes de retirar una carpeta comprobar los adjuntos en su raíz y cualquier edición del usuario. La retirada de una versión no incluye los datos, las copias cifradas ni los intérpretes compartidos.

Las pruebas del instalador 1.x se conservan como antecedentes de compatibilidad. Los controles nuevos usan `.github/workflows/proyecto-zip.yml` y no generan instaladores ni publican artefactos.
