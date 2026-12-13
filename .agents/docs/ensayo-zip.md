# Verificación del ZIP · 13/12/2026

## Entrega 2.1.0

Primera entrega con el nombre Multitas. No hay versiones anteriores en uso, así que el ensayo no prueba transiciones entre versiones: extrae la misma entrega en dos carpetas y comprueba que la segunda reabre los datos de la primera. Usar perfiles temporales, sin expedientes reales. Las aprobaciones del ensayo son sintéticas. No se distribuyen claves, respaldos ni historial. La prueba en la VM de escritorio se realiza separada del flujo de Windows Server, siguiendo el [piloto](piloto.md).

## Ensayo reproducible

1. Ejecutar [Proyecto ZIP](../../.github/workflows/proyecto-zip.yml). La entrega se crea con una clave efímera en un entorno sin expedientes. Antes de extraerla en las dos carpetas, [entregas_zip.py](../tests/entregas_zip.py) comprueba la firma y la huella que devolvió el constructor. El canal de confianza es el propio entorno de compilación. Las pruebas independientes de rechazo usan huellas y claves externas.
2. En la primera carpeta, preparar y ejecutar [ensayo_zip.py](../tests/ensayo_zip.py) con su entorno. El script exige una carpeta de prueba marcada y vacía. Registra la aprobación de un caso sintético ya revisado, modifica el Word con una biblioteca de edición, genera una copia cifrada con clave aleatoria transitoria, la restaura en otra carpeta y compara inventarios.
3. En la segunda, preparar y ejecutar el mismo ensayo con `--reabrir`. Debe conservarse la aprobación y coincidir cada huella del inventario, la configuración y el respaldo. Las pruebas de perfiles de Windows y macOS comprueban además la lectura del archivo propio y la denegación del archivo ajeno en ambos sentidos, sin cambiar los permisos de los datos.
4. Ejecutar `python -m unittest discover -s .agents/tests -p test_proyecto_zip.py -v`. Se rechazan la huella externa incorrecta, otra clave, módulos incompatibles, recursos adicionales y alteraciones. Con un escritor activo, la comprobación espera, finaliza al liberarse el bloqueo y conserva el archivo del bloqueo.

## Ensayos complementarios en Linux x64

- En un entorno aislado con Bubblewrap, habilitar solo las herramientas de sistema necesarias, sin comandos Git, Python ni uv. Con perfil vacío y los directorios de caché y datos dentro de ese perfil, abrir Codex CLI 0.177.1 en la raíz y pedir «Prepará todo lo necesario para empezar». El agente preparó el entorno y el lector identificó una página y un acta. Este aislamiento no equivale a una instalación de Windows o macOS del comprador.
- Repetir en otra extracción limitando el sistema de archivos temporal a 1 MiB. La preparación se detuvo indicando falta de espacio. Desactivar la red del entorno y repetir sin límite de almacenamiento. Se informó la falla de descarga. Devolver la conexión y reintentar. El ejemplo pasó. Una vez preparada, la copia pudo repetir el diagnóstico sin conexión.
