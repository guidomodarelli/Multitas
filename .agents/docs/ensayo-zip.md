# Verificación del ZIP · 13/12/2026

## Entrega 2.0.2

La transición vigente usa como origen el commit `420bb01` (2.0.1) y como candidata la 2.0.2. La prueba histórica de 2.0.1 se reproduce desde [el flujo anterior](https://github.com/guidomodarelli/Redaccion-de-actas/blob/420bb01c06ac051279125975b56288cda74fcfc6/.github/workflows/proyecto-zip.yml). La prueba en la VM de escritorio se realiza separada del flujo de Windows Server, siguiendo el [piloto](piloto.md).

## Referencia de la entrega 2.0.1

Usar perfiles temporales, sin expedientes reales. Las aprobaciones del ensayo son sintéticas. No se distribuyen claves, respaldos ni historial. La referencia anterior es el ZIP con tres guías del commit `a7e53b6` (2.0.0). La candidata 2.0.1 se prepara en otra carpeta. Las dos conservan la cobertura `ar-b` 1.0.0.

## Ensayo reproducible

1. Ejecutar [Proyecto ZIP](../../.github/workflows/proyecto-zip.yml). Las dos entregas se crean con la misma clave efímera en un entorno sin expedientes. Antes de extraerlas, [entregas_zip.py](../tests/entregas_zip.py) comprueba la firma y la huella que devolvió cada constructor. El canal de confianza es el propio entorno de compilación. Las pruebas independientes de rechazo usan huellas y claves externas.
2. En la primera carpeta, preparar y ejecutar [ensayo_zip.py](../tests/ensayo_zip.py) con su entorno. El script exige una carpeta de prueba marcada y vacía. Registra la aprobación de un caso sintético ya revisado, modifica el Word con una biblioteca de edición, genera una copia cifrada con clave aleatoria transitoria, la restaura en otra carpeta y compara inventarios.
3. En la segunda, preparar y ejecutar el mismo ensayo con `--reabrir`. Debe conservarse la aprobación y coincidir cada huella del inventario, la configuración y el respaldo. Las pruebas de perfiles de Windows y macOS comprueban además la lectura del archivo propio y la denegación del archivo ajeno en ambos sentidos, sin cambiar los permisos de los datos.
4. Ejecutar `python -m unittest discover -s .agents/tests -p test_proyecto_zip.py -v`. Se rechazan la huella externa incorrecta, otra clave, módulos incompatibles, recursos adicionales y alteraciones. Con un escritor activo, la comprobación espera, finaliza al liberarse el bloqueo y conserva el archivo del bloqueo. La configuración anterior de prueba se detecta sin importarla ni editarla.

## Ensayos complementarios en Linux x64

- En un entorno aislado con Bubblewrap, habilitar solo las herramientas de sistema necesarias, sin comandos Git, Python ni uv. Con perfil vacío y los directorios de caché y datos dentro de ese perfil, abrir Codex CLI 0.177.1 en la raíz y pedir «Prepará todo lo necesario para empezar». El agente preparó el entorno y el lector identificó una página y un acta. Este aislamiento no equivale a una instalación de Windows o macOS del comprador.
- Repetir en otra extracción limitando el sistema de archivos temporal a 1 MiB. La preparación se detuvo indicando falta de espacio. Desactivar la red del entorno y repetir sin límite de almacenamiento. Se informó la falla de descarga. Devolver la conexión y reintentar. El ejemplo pasó. Una vez preparada, la copia pudo repetir el diagnóstico sin conexión.
- En una copia descartable de 2.0.1, ocultar temporalmente el directorio `pymupdf` del entorno local. La comprobación terminó con código 1. Se retomó el trabajo en 2.0.0 con `--reabrir`, se repuso la biblioteca y se verificó de nuevo la candidata. Preparar y retirar otra extracción temporal, y comprobar ambas carpetas restantes. En cada lectura se conservaron el Word editado, los originales, las aprobaciones, la configuración y el respaldo. Esta prueba simula una biblioteca ausente y ejecuta la recuperación manual real.
