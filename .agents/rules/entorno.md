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
- **Mantenimiento de los scripts de instalación:** `setup.ps1` se guarda en UTF-8 con BOM y sin comillas dobles dentro del código Python que pasa como argumento, porque Windows PowerShell 5.1 rompe las tildes sin BOM y elimina esas comillas. `setup.sh` debe seguir siendo compatible con el bash 3.2 de macOS.
