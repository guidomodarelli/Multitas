# Regla: entorno de ejecución (no asumir nada instalado)

Los scripts de las skills tienen que poder ejecutarse en cualquier máquina. **No asumir que nada está instalado**: ni Python, ni pip, ni los paquetes, ni gestores como winget, Homebrew o apt, ni utilidades como curl, wget o sudo. Hay que comprobar cada herramienta antes de usarla.

- **Autorización:** el agente tiene autorización completa para instalar lo que falte (Python, pip, el entorno virtual y los paquetes de `.agents/requirements.txt`) sin preguntar.
- **Preparar el entorno antes de usar un script que lo necesite** (`extraer_acta.py`, `md_to_pdf.py`, `previsualizar_pdf.py`). El script de instalación se puede ejecutar varias veces sin efectos adversos: si ya está todo, solo lo verifica.

  Windows (funciona con el PowerShell 5.1 que trae Windows):
  ```powershell
  powershell -NoProfile -ExecutionPolicy Bypass -File .agents/scripts/setup.ps1
  ```

  macOS y Linux (en Git Bash delega en `setup.ps1`):
  ```bash
  bash .agents/scripts/setup.sh
  ```
- **Intérprete:** los scripts se ejecutan con el Python del entorno virtual: `.venv/Scripts/python.exe` en Windows y `.venv/bin/python` en macOS y Linux. `extraer_articulo.py` usa solo la biblioteca estándar y funciona con cualquier Python 3.10 o superior.
- **Qué hacen los scripts de instalación:** buscan Python 3.10 o superior. Si no lo encuentran, lo instalan con la primera vía disponible:
  - **Windows:** winget, o el instalador oficial de python.org para el usuario, sin permisos de administrador.
  - **macOS:** Homebrew, o el paquete oficial de python.org.
  - **Linux:** el gestor del sistema (apt, dnf, yum, zypper, apk o pacman) si hay permisos de administrador; si no, `uv` en el directorio del usuario.

  Después crean `.venv` en la raíz del proyecto, aseguran pip e instalan `.agents/requirements.txt`.
- **Dependencias:** las versiones probadas están fijadas en `.agents/requirements.txt`. Si se agrega o actualiza un paquete, actualizar ese archivo y volver a ejecutar el script de instalación.
- **Rutas largas en Windows (`core.longpaths`), solo como respaldo:** la solución principal es que ninguna ruta del repositorio supere los 100 caracteres (ver "Largo máximo de las rutas" en `organizacion-casos.md`), así el repositorio funciona sin configuración extra. `core.longpaths` solo hace falta si se clona en una carpeta de más de 158 caracteres o si alguna ruta se pasó del máximo. Sin esa opción, git falla con "Filename too long" al clonar o al hacer checkout. En ese caso, en Windows:
  - **Al clonar,** activarlo para ese clon, ejecutando el comando desde la carpeta padre:
    ```bash
    git clone -c core.longpaths=true https://github.com/guidomodarelli/Redaccion-de-actas.git
    ```
    El destino tiene que ser una ruta **relativa**: sin destino, como en el ejemplo, o con un nombre de carpeta simple. Con un destino absoluto, Git para Windows falla con "could not create work tree dir … Invalid argument". Tampoco sirve `git -c core.longpaths=true clone …`: el clon termina, pero la opción no queda guardada y después git vuelve a fallar con las rutas largas.
  - **En un clon existente,** verificar con `git config --get core.longpaths` y, si no devuelve `true`, activarlo en el repositorio:
    ```bash
    git config core.longpaths true
    ```
  - Se configura a nivel del repositorio (`--local`), no global, para no cambiar el comportamiento de otros repositorios. Si el usuario lo prefiere global, lo configura él con `git config --global core.longpaths true`.
- **Mantenimiento de los scripts de instalación:** `setup.ps1` se guarda en UTF-8 con BOM y sin comillas dobles dentro del código Python que pasa como argumento, porque Windows PowerShell 5.1 rompe las tildes sin BOM y elimina esas comillas. `setup.sh` debe seguir siendo compatible con el bash 3.2 de macOS.

## OCR opcional en el clon

El PDF de texto funciona sin OCR. Con Tesseract instalado, ejecutar el setup habitual con la variable de entorno `DESCARGOS_OCR=1` para preparar el modelo local en español. Se verifica su SHA-256 antes de instalar. Si falta Tesseract o el modelo, continuar con inspección visual. Límite por entrada de lote de 64 MiB y 200 páginas, hasta 24 millones de píxeles por representación de OCR y 20 segundos por orientación. Procesar en memoria las copias de lectura. Para archivos mayores, protegidos o ilegibles, conservar íntegro el original y gestionar la revisión individual.
