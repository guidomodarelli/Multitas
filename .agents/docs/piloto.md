# Comprobación del piloto

Usar una instalación de ensayo y documentos ficticios. Los resultados obtenidos bajo Wine y las pruebas de Bash 3.2 en Linux quedan identificados en el [informe](verificacion-1-7.md). La tabla siguiente describe pruebas pendientes en los equipos objetivo.

## Datos mínimos del primer equipo

Registrar la edición y versión del sistema operativo, arquitectura, espacio disponible, si las cuentas son individuales o compartidas, permisos de instalación, conectividad, cliente de IA y versión. No incluir nombres de clientes, claves, rutas de usuario, identificadores del equipo ni datos de actas.

## Instalación y uso en Windows

Para repetir el ensayo local, seguir [Windows desde Linux](windows-desde-linux.md). La VM existente se conserva para pruebas posteriores.

Las plataformas objetivo son Windows y macOS. El primer entorno de prueba de Windows es Windows 11 x64. Preparar dos cuentas locales de prueba independientes en un equipo sin Git ni Python y sin expedientes. La persona que prueba el chat necesita acceso autorizado al cliente de IA. La comprobación del instalador se realiza antes de instalar herramientas de desarrollo.

| Ejercicio | Qué hacer | Evidencia necesaria |
|---|---|---|
| Instalación limpia | Con la cuenta A, abrir el ejecutable verificado y elegir «Instalar y comprobar». Usar el acceso directo y «Crear ejemplo». | Versión, resultado del diagnóstico, acceso directo funcional, espacio vacío al inicio y lectura del ejemplo sin comandos. |
| Chat individual | Usar espacios distintos para Claude Code y Codex. Seguir el [ejercicio de conversación](verificacion-1-7.md#conversaciones-con-los-clientes) con el PDF de dos páginas, sin habilitar el panel. | Cantidad de consultas adicionales, titular y órgano del ejemplo, huellas del original y de la corrección, verificación y páginas del PDF pedido. |
| Contradicción | Repetir con el ejemplo de autoridades distintas y sin responder la aclaración. | Una consulta que identifique las dos autoridades y explique qué queda pendiente. El original permanece en la entrada y no se crea el expediente. |
| Actualización y vuelta atrás | En la edición anterior usar «Administrar versiones», elegir el archivo `.margen` firmado y pulsar «Verificar y actualizar». Repetir con el instalador nuevo en otra instalación de prueba. Reabrir, corregir y volver a la versión anterior tras revisar las advertencias. | Comparar en cada paso las huellas del original, el PDF aprobado, el DOCX editado y el respaldo. Confirmar la versión activa con el diagnóstico. |
| Equipo compartido | En la cuenta B instalar el mismo paquete. Intentar abrir únicamente el documento ficticio de A en la ubicación conocida. Intercambiar las cuentas y repetir. | Cada cuenta ve sus documentos y no puede leer los de la otra. No cambiar permisos para forzar el resultado. |
| Reinstalación y recuperación | Crear un respaldo cifrado de A, cerrar la aplicación, elegir «Desinstalar y conservar los datos» y reinstalar. En «Recuperar datos», restaurar en una carpeta nueva y verificar antes de usarla. | El acceso autorizado vuelve a funcionar, la copia conserva las huellas y el usuario B sigue sin tener acceso. La contraseña se ingresa solo en el equipo. |

Usar «Descargar diagnóstico sin datos privados» para las versiones. Revisarlo antes de adjuntarlo. En las capturas recortar cuentas, rutas e identificadores. Identificar cada ejercicio por versión, entorno, resultado, fecha y enlace al comprobante. Si una política del equipo impide ejecutar una versión de ensayo, registrar el bloqueo y mantenerla vigente.

## Instalación y uso en macOS

En un Mac o en una VM autorizada sobre hardware Apple, registrar versión, arquitectura, espacio, permisos y conexión. Probar Intel y Apple Silicon por separado. Verificar la firma, la notarización y la apertura desde Finder con las protecciones del sistema activas. Repetir los ejercicios anteriores con dos cuentas estándar, instalación limpia, actualización, reversión, separación de archivos y recuperación. Registrar qué versiones se probaron. No presentar como disponible el instalador hasta demostrar el recorrido nativo.

## Verificación técnica en copias separadas

En Windows con Git Bash y en macOS, usar una copia de prueba con las dependencias del proyecto. Registrar `bash --version`, `git --version`, la versión de Python y el sistema. Ejecutar los [controles del proyecto](verificacion-1-7.md#controles-del-proyecto) y guardar los totales y los motivos de las omisiones. Para repetir el diagnóstico con bloqueo, ejecutar `python -m unittest discover -s .agents/tests -p test_hooks.py -k diagnosis -v`. Los repositorios remotos del ejercicio son temporales y locales.

El control de sincronización de un clon en macOS es independiente de ofrecer un instalador para ese sistema. Para anunciar esa compatibilidad aún se requiere comprobar el programa, su firma y sus permisos en las arquitecturas previstas.
