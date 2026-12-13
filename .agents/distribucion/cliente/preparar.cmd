@echo off
setlocal EnableExtensions DisableDelayedExpansion
rem Preparacion interna del ZIP para Windows x64. No se modifican directivas.
if /i not "%PROCESSOR_ARCHITECTURE%"=="AMD64" (
    echo La preparacion de Windows requiere x64. 1>&2
    exit /b 1
)
pushd "%~dp0..\.." || exit /b 1
set "systemTools=%SystemRoot%\System32"
set "version=0.13.12"
set "checksum=12c4aa5774d2924cbc8b9b7a6b351951f9dfc5d7f11995742ed558434114bd1d"
set "python=.venv\Scripts\python.exe"
set "UV_NO_CONFIG=1"
set "started="
set "temporary="
set "result=1"

rem Solo consultar atributos y espacio. No se carga ningun archivo de PowerShell.
"%systemTools%\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; foreach ($name in '.venv','.preparacion.lock') { if ((Test-Path -LiteralPath $name) -and ((Get-Item -Force -LiteralPath $name).Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Se encontro un enlace en el lugar del entorno o del bloqueo.' } }; foreach ($folder in (Get-Location).Path,$env:TEMP,$env:USERPROFILE) { $root=[IO.Path]::GetPathRoot($folder); if ($root -match '^[A-Za-z]:' -and [IO.DriveInfo]::new($root).AvailableFreeSpace -lt 128MB) { throw 'Falta espacio para preparar el entorno. Libera espacio y volve a intentar.' } }"
if errorlevel 1 goto finish

rem El descriptor mantiene la reserva hasta terminar la subrutina, incluso si falla.
call :prepare 9>>".preparacion.lock"
if not defined started echo Otra preparacion o un problema de acceso impide bloquear la carpeta. Reintenta al terminar. 1>&2
:finish
if defined temporary rmdir /s /q "%temporary%"
popd
exit /b %result%

:prepare
set "started=1"
if not defined TEMP exit /b 1
set "candidate=%TEMP%\multitas-%RANDOM%-%RANDOM%-%RANDOM%"
mkdir "%candidate%" || exit /b 1
set "temporary=%candidate%"
set "archive=%temporary%\uv.zip"
"%systemTools%\curl.exe" -q --fail --silent --show-error --location --proto "=https" --retry 2 "https://github.com/astral-sh/uv/releases/download/%version%/uv-x86_64-pc-windows-msvc.zip" --output "%archive%"
if errorlevel 1 (
    echo No se pudo descargar uv. Revisa la conexion y el espacio disponible. 1>&2
    exit /b 1
)
"%systemTools%\certutil.exe" -hashfile "%archive%" SHA256 > "%temporary%\huella.txt"
if errorlevel 1 exit /b 1
"%systemTools%\findstr.exe" /i /l /x /c:"%checksum%" "%temporary%\huella.txt" >nul
if errorlevel 1 (
    echo La descarga de uv no coincide con la huella esperada. 1>&2
    exit /b 1
)
"%systemTools%\tar.exe" -xf "%archive%" -C "%temporary%" uv.exe
if errorlevel 1 exit /b 1
if not exist "%python%" (
    "%temporary%\uv.exe" venv --managed-python --python 3.13.18 .venv
    if errorlevel 1 exit /b 1
)
"%temporary%\uv.exe" pip install --python "%python%" --require-hashes -r .agents\requisitos.txt
if errorlevel 1 exit /b 1
"%python%" -I -B .agents\scripts\biblioteca_windows.py
if errorlevel 1 exit /b 1
"%python%" -B .agents\scripts\comprobar.py
if errorlevel 1 exit /b 1
set "result=0"
exit /b 0
