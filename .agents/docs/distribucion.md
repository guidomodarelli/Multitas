# Entrega del proyecto por ZIP · versión 2.0.2

El único producto que se entrega es `Margen-2.0.2.zip`. Contiene una carpeta que se abre en Claude Code o Codex. El cliente escribe «Prepará todo lo necesario para empezar» y el agente prepara el entorno y comprueba el lector. Las instrucciones y los documentos se trabajan en el chat. La cuenta de IA y su consumo son independientes. Nunca enviar el clon del repositorio, una carpeta de trabajo, los expedientes ni las claves.

## Preparar una entrega privada

1. Revisar los orígenes y destinos autorizados en `.agents/distribucion/proyecto.json`. Cada huella corresponde al contenido UTF-8 con saltos de línea LF. Revisar individualmente los cambios de recursos antes de actualizar sus huellas. Las dependencias de `requisitos.txt` usan versiones y hashes fijados para Python 3.13. El proyecto no incluye binarios, instalador, servidor, interfaz de escritorio, configuración personal, hooks ni historial Git, salvo las tres guías en PDF de `guias/` (ver «Guías para el cliente»).
2. Desde la raíz ejecutar `python .agents/distribucion/proyecto.py <salida-nueva> <clave-externa>` con el entorno del proyecto. La clave Ed25519 de 32 bytes debe permanecer fuera del repositorio. Usar una clave independiente para ensayos. El constructor no reemplaza un ZIP existente. Registrar versión, commit, huella del ZIP y resultados de las pruebas. Verificar que el ZIP tenga una sola raíz y abrir **esa carpeta**, incluso al usar un explorador que oculta los nombres con punto.
3. El inventario firmado vincula la versión, el motor, los módulos y los recursos. La clave pública adjunta permite comprobar la coherencia interna. Para verificar la procedencia de la entrega, comunicar la huella SHA-256 del ZIP por un canal confiable independiente y compararla antes de abrirlo. La firma interna sola no acredita el origen de una descarga sustituida en su totalidad.
   Antes de extraer, desde una copia de desarrollo confiable, ejecutar `python .agents/distribucion/verificar_zip.py <zip> <sha256-esperado> <clave-pública-base64>`. Tomar la huella y la clave de la entrega autorizada por un canal independiente, nunca del ZIP recibido. Este control comprueba la firma de los metadatos, la lista exacta de recursos, sus huellas y la compatibilidad del motor y módulos con la copia de confianza. Si falla, no abrir ni ejecutar el proyecto. El cliente que recibe el ZIP debe poder contrastar su huella con la referencia externa antes de abrir la carpeta.
4. Repetir el [piloto](piloto.md) antes de anunciar compatibilidad. Probar primero con documentos ficticios. La preparación descarga uv verificado en una carpeta temporal y usa un Python administrado por usuario. Las dependencias quedan en `.venv`. No habilitar permisos globales ni modificar políticas para sortear un bloqueo.
5. El titular entrega manualmente el ZIP limpio. La generación no publica ni envía archivos. No usar claves de ensayo para presentar una entrega como comercialmente firmada.

## Actualización, recuperación y retiro

Descomprimir la versión nueva por separado. No sobrescribir una copia anterior con adjuntos o correcciones. Pedir la preparación en el nuevo chat. Se conservan la configuración por usuario y los datos fuera de la carpeta. Conservar la versión anterior para reabrirla si la preparación falla. Evitar editar un mismo expediente desde dos sesiones. Conservar todos los originales y detenerse si la ubicación configurada no está disponible. Nunca reponer una carpeta de datos ausente con una vacía.

Las copias anteriores con instalador y las de desarrollo son independientes. Para trasladar expedientes usar [copias y recuperación](datos.md) con autorización, sin mover ni sobrescribir los originales. Antes de retirar una carpeta comprobar los adjuntos en su raíz y cualquier edición del usuario. La retirada de una versión no incluye los datos, las copias cifradas ni los intérpretes compartidos.

Las pruebas del instalador 1.x se conservan como antecedentes de compatibilidad. Los controles nuevos usan `.github/workflows/proyecto-zip.yml` y no generan instaladores ni publican artefactos.

## Guías para el cliente

El ZIP incluye tres guías en PDF, en `guias/`: «Me llegó una multa en la Provincia de Buenos Aires: qué hago» (`que-hago-con-una-multa.pdf`), «Qué revisar en tu acta» (`que-revisar-en-tu-acta.pdf`) y «Guía de fotomultas» (`guia-de-fotomultas.pdf`). Las fuentes `.md` y los PDF ya generados están en `.agents/distribucion/guias/`; solo viajan los PDF, que se versionan con una excepción en `.gitignore` y se inventarían con su huella en `proyecto.json`. Los PDF se copian sin normalizar saltos de línea y el control de información privada se hace sobre el `.md` vecino.

Para actualizar una guía: verificar de nuevo cada cita en la fuente oficial (regla `verificacion-normativa.md`), cambiar la fecha de verificación del texto, regenerar el PDF con `.agents/skills/generar-pdf/scripts/md_to_pdf.py`, revisar las páginas con `previsualizar_pdf.py` y actualizar la huella en `proyecto.json`. Las guías no llevan datos de expedientes.

## Windows 11 x64

El agente ejecuta `cmd.exe /d /c .agents\scripts\preparar.cmd` en la raíz. No se incluye un archivo de PowerShell para la preparación. Se consulta el espacio y se comprueban los atributos con Windows PowerShell, sin alterar sus directivas. Se requieren las herramientas de sistema curl.exe, certutil.exe, findstr.exe y tar.exe. Se verifica la huella de uv antes de extraerlo y se instalan las dependencias fijadas en el entorno privado.

En un equipo sin Visual C++ instalado, la biblioteca de PyMuPDF puede no encontrar el runtime del entorno virtual. El control de Windows verifica la huella de `msvcp140.dll` de msvc-runtime 14.51.36231 y publica una copia junto al lector dentro de `.venv`. Si hay una biblioteca diferente se detiene sin reemplazarla. No se escribe en System32, no se requieren permisos de administración ni se distribuyen DLL en el ZIP.

## Controles de la entrega 2.0.2

- El ZIP identifica sistemas objetivo, Python, motor y módulos. La entrega es manual, por lo que se informa que no hay consulta remota de versiones. El diagnóstico detecta la configuración estándar de 1.x sin importar ni mostrar rutas de cliente.
- Antes de descargar uv se comprueba una reserva mínima de 128 MiB por ubicación local para el archivo y su extracción. No es una estimación de todo el espacio requerido por Python y las dependencias. Destinar espacio adicional para la compilación en Intel. Ante un corte o espacio insuficiente, resolver la causa y repetir el pedido en la carpeta nueva.
- Un bloqueo local por carpeta impide dos preparaciones simultáneas antes de crear el entorno. La comprobación final espera hasta diez segundos por cada bloqueo de preparación y escritura. Si continúa ocupado, reintentar al terminar la otra operación. Los bloqueos los libera el sistema operativo. No borrar los archivos de bloqueo.
- Ante una falla de arranque, conservar la copia anterior y abrirla sin reemplazar el espacio privado. Confirmar con el diagnóstico y el listado de casos que se lee el expediente. Esta vuelta atrás es manual. El control no sustituye una revisión de cambios en la cobertura normativa antes de volver a usar una versión anterior.

Consultar el [ensayo de transición entre versiones](ensayo-zip.md).
