# Probar Margen en Windows desde Linux

Guía interna para Claude Code y Codex. Conservar la máquina del ensayo del 12/12/2026. No borrarla, reinstalarla ni sobrescribir su disco, sus variables de firmware o su TPM. Para una primera instalación en blanco usar otra carpeta. Mantener los discos, las credenciales de laboratorio, las claves y las capturas fuera de Git.

## Reabrir la VM existente

En el lanzador de aplicaciones de Linux buscar «Windows 11 — Ensayo de Margen». Desde una terminal de Linux se puede abrir con estos comandos.

```bash
cd ~/.local/share/margen-ensayo/windows-DsJzwjdh
./maquina.sh escritorio
```

Para control sin ventana ejecutar en su lugar lo siguiente desde esa misma carpeta.

```bash
systemd-run --user --unit="margen-windows-$(date +%s)" --working-directory="$PWD" \
  --property=UMask=0077 "$PWD/maquina.sh"
python control.py query-status query-kvm
python control.py foto
magick pantalla.ppm pantalla.png
```

Usar un solo arranque a la vez. Si existe `monitor.sock`, consultar primero el estado. Nunca abrir el mismo disco con dos procesos. Esperar la pantalla de inicio de sesión. Seleccionar el primer perfil estándar y ejecutar `python perfil.py a` únicamente con el cuadro de contraseña enfocado. Usar `b` para el segundo perfil ya configurado. Este auxiliar local escribe la clave de prueba en la VM. No mostrar sus archivos ni confundirlos con credenciales reales. No usar `nuevo` para volver a entrar.

El monitor QMP y la consola VNC se limitan a sockets Unix en la carpeta privada. Tomar una captura antes de usar coordenadas. Por ejemplo, `python control.py clic=400,280 clic=400,280 esperar=2 foto` hace doble clic a resolución original y actualiza la captura. `tecla=meta_l-e` abre el Explorador y `tecla=ret` confirma. Dejar que Windows complete cada transición. Si la entrada pierde teclas, espaciar los eventos y verificar el foco.

Apagar desde Inicio → Encendido → Apagar y esperar la salida de QEMU. Con la VM detenida, conservar juntos `disco.qcow2`, `variables.fd`, `tpm/`, el firmware, el entorno, los medios y los auxiliares locales. Una copia del disco por sí sola no conserva todo el estado. La edición de evaluación es temporal. Revisar su vigencia antes de repetir el ensayo.

## Crear otro equipo en blanco

1. En Linux x64 verificar `test -r /dev/kvm && test -w /dev/kvm`, memoria y almacenamiento. Reservar 8 GiB de RAM para el invitado y espacio para el disco dinámico de hasta 96 GiB, la ISO y las herramientas. Usar una carpeta nueva y privada.
2. Instalar QEMU x86, qemu-img, firmware UEFI OVMF, swtpm, xorriso y la interfaz GTK. En Arch se usaron paquetes de los repositorios configurados, extraídos localmente sin sudo. Para repetir en el mismo equipo se puede reutilizar el entorno de herramientas, sin copiar ningún disco de datos.

```bash
set -eu
umask 077
base="$HOME/.local/share/margen-ensayo"
original="$base/windows-DsJzwjdh"
destino=$(mktemp -d "$base/windows-XXXXXXXX")
cd "$destino"
cp -a "$original"/{entorno,entorno.sh,maquina.sh,control.py,perfil.py} .
mkdir tpm medio
source ./entorno.sh
qemu-img create -f qcow2 disco.qcow2 96G
cp entorno/usr/share/edk2/x64/OVMF_VARS.4m.fd variables.fd
```

3. Si se prepara en otro host Arch, obtener las URL y las huellas con `pacman -Sp --print-format '%n %l %h' qemu-system-x86 qemu-img edk2-ovmf swtpm libisoburn qemu-ui-gtk`. Incluir las dependencias del host. Comprobar cada descarga con `sha256sum -c` antes de extraer. La VM original guarda las listas y el procedimiento en `paquetes.txt`, `graficos.txt` e `instalar.sh`. Su `entorno.sh` configura PATH, LD_LIBRARY_PATH y QEMU_MODULE_DIR dentro del proceso.
4. Descargar [Windows 11 Enterprise de evaluación](https://www.microsoft.com/es-es/evalcenter/download-windows-11-enterprise) x64 en español como `windows.iso` en la carpeta nueva. Se puede reutilizar la ISO local comprobando primero `(cd "$original" && sha256sum -c windows.sha256)` y copiándola con `cp --reflink=auto "$original/windows.iso" .`. Esa suma local detecta cambios posteriores a la descarga. Para una ISO nueva cotejar con la referencia que publique Microsoft.
5. Verificar la firma del boletín del canal y la huella del ejecutable según [distribución](distribucion.md). Copiar únicamente el instalador a `medio/Margen.exe`. No montar el repositorio, perfiles personales ni carpetas de expedientes. Crear el CD y arrancar.

```bash
xorriso -as mkisofs -J -r -V MARGEN -o margen.iso medio
systemd-run --user --unit="margen-instalacion-$(date +%s)" --working-directory="$PWD" \
  --property=UMask=0077 "$PWD/maquina.sh" instalacion
sleep 3
python control.py query-kvm tecla=spc esperar=2 foto
```

6. Confirmar KVM activo, Q35, UEFI, TPM 2.0, seis núcleos y red desconectada. Durante el primer arranque pulsar espacio al pedido del DVD. En el instalador seleccionar solo el disco virtual vacío de 96 GiB. Ante cualquier otro disco, detenerse. Dejar que reinicie desde el disco. Cuando aparezca la selección de región, retirar el DVD con `python control.py 'hmp=eject windows'`.
7. Preparar dos cuentas estándar locales independientes. Para reproducir el aprovisionamiento de este ensayo usar el [modo auditoría de Microsoft](https://learn.microsoft.com/es-es/windows-hardware/manufacture/desktop/boot-windows-to-audit-mode-or-oobe?view=windows-11) con `tecla=ctrl-shift-f3`. En el escritorio de auditoría cancelar el diálogo inicial de Sysprep. Usar una copia privada de `laboratorio/Inicio.cmd` y un XML de respuesta propio con credenciales de ensayo nuevas. El XML local original contiene una clave de prueba y no se comparte. Configurar en oobeSystem dos LocalAccount del grupo Users y una cuenta de mantenimiento de Administrators. Ejecutar Sysprep con `/oobe /reboot /unattend:` y la ruta del XML. Retirar el medio de preparación antes de entrar con los perfiles estándar. No instalar herramientas de desarrollo.

## Verificar una versión

- Distinguir primera instalación, nueva cuenta y actualización. Una cuenta vacía en un sistema ya utilizado no acredita por sí sola una máquina limpia. El ejecutor de Actions tiene herramientas de desarrollo.
- Para sustituir el medio con la máquina encendida crear otra ISO de nombre nuevo y usar `python control.py 'hmp=change pruebas nuevo.iso raw read-only' 'hmp=info block'`. No modificar un medio ya montado. Para controles independientes usar `control.iso` y los auxiliares `Antes.cmd` y `Despues.cmd`. La letra del CD puede variar.
- Registrar edición, compilación, arquitectura, espacio, permisos, ausencia de instalación previa, Git, Python y paquetes de Store. Descartar alias vacíos. Después probar por doble clic el instalador, «Instalar y comprobar», el acceso directo y «Crear ejemplo». Comprobar el PDF y los permisos desde ambas cuentas según [el piloto](piloto.md).
- Si falla el arranque, extraer el paquete verificado en una carpeta temporal y ejecutar allí `runtime\\python.exe -I -B .agents\\scripts\\escritorio.py --comprobar`. Guardar el error recortado. En 1.8.1 faltaba `msvcp140.dll` para PyMuPDF. La prueba diferencial cambió de código 1 a `MARGEN_OK` con código 0 al agregar solo esa DLL en la copia temporal. No copiar bibliotecas a System32. Repetir con el instalador reconstruido.
- Guardar huellas, versiones, capturas recortadas, pasos y resultados fuera del repositorio. Registrar evidencia depurada en la issue. No acreditar conversaciones con IA, aprobación del cliente ni otros ejercicios que no se ejecutaron.
