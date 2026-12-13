# Ensayo de la entrega ZIP

Usar material sintético y cuentas del sistema separadas. Registrar versión del proyecto, sistema, arquitectura, espacio, permisos, conectividad y versión de Claude Code o Codex. No registrar identificadores de equipo, personas, rutas privadas o claves.

## Recorrido de la persona usuaria

1. Descargar el ZIP, comprobar su huella y descomprimirlo en una carpeta personal. Abrir en Claude Code o Codex la carpeta que contiene `EMPEZA-ACA.md`.
2. Escribir «Prepará todo lo necesario para empezar». Verificar que el agente complete la preparación sin pedir comandos al cliente. Registrar las autorizaciones del sistema y probar un segundo pedido sin descargas. Ante un corte, volver a intentar sin borrar los datos.
3. Adjuntar el [ejemplo ficticio de dos hojas](../tests/acta_sintetica.py) ya generado. Pedir un análisis y una corrección. Repetir con la variante contradictoria y confirmar que la pregunta se refiere a los documentos. Comprobar que no cambie el original. Revisar el PDF autorizado y el DOCX editado.
4. Abrir una segunda copia del ZIP, comprobar los datos, volver a la primera y cotejar originales, correcciones y aprobaciones. Probar archivo alterado, dependencia ausente y desconexión de la unidad. Comprobar que el fallo no modifique la copia útil. Probar [respaldo y recuperación](datos.md).
5. Repetir en otra cuenta estándar y comprobar en ambos sentidos que no permite leer documentos ajenos.

## Sistemas y evidencia

Probar Windows x64, macOS Intel y Apple Silicon. La primera preparación necesita internet y espacio para Python, el entorno y las dependencias. En Mac Intel comprobar Rust, herramientas de compilación y OpenSSL para la biblioteca criptográfica. Registrar las versiones y los resultados por plataforma. La VM local de [Windows desde Linux](windows-desde-linux.md) se conserva. Para probar la entrega nueva usar una copia separada y el ZIP, sin montar repositorios ni datos personales.

El flujo `proyecto-zip.yml` crea una entrega de ensayo, prueba el paso de 2.0.1 a 2.0.2 en carpetas distintas y prueba preparación, lectura y operación documental con scripts. El entorno de Actions ya tiene herramientas de desarrollo. Quedan separados el ensayo de los comandos, el uso real del chat y la evaluación en un equipo limpio del piloto. El producto ZIP no entrega ejecutables propios de Windows o Mac. La firma de editor, la notarización y los controles de Finder de los instaladores 1.x son históricos.


En Windows 11 de escritorio registrar `Get-ExecutionPolicy` antes y después. Con una cuenta estándar y la directiva predeterminada, preparar el ZIP nuevo en una carpeta con espacios. Comprobar el diagnóstico, la apertura de un PDF y el listado de casos. Repetir la preparación y confirmar que no cambian la política ni las huellas. Conservar la versión anterior si el equipo bloquea algún paso.
