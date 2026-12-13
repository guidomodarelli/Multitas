# Preparacion privada y no interactiva para el agente.
$ErrorActionPreference = 'Stop'
$Version = '0.13.12'
$Checksum = '12c4aa5774d2924cbc8b9b7a6b351951f9dfc5d7f11995742ed558434114bd1d'
if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64') { throw 'La preparacion de Windows requiere x64.' }
$Temporary = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
$PreviousConfig = $env:UV_NO_CONFIG
$PreparationLock = $null
Push-Location -LiteralPath (Join-Path $PSScriptRoot '..\..')
try {
    $LockPath = Join-Path (Get-Location).Path '.preparacion.lock'
    if ((Test-Path -LiteralPath $LockPath) -and ((Get-Item -Force -LiteralPath $LockPath).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'El bloqueo de preparacion no puede ser un enlace.'
    }
    try {
        $PreparationLock = [IO.File]::Open($LockPath, 'OpenOrCreate', 'Write', 'None')
    } catch [IO.IOException] {
        throw 'Otra preparacion o un problema de acceso impide bloquear la carpeta. Reintenta al terminar.'
    }
    if ((Test-Path .venv) -and ((Get-Item -Force .venv).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'Se encontro un enlace en el lugar del entorno privado.'
    }
    New-Item -ItemType Directory -Path $Temporary | Out-Null
    $MinimumBytes = 128MB
    foreach ($Directory in @($Temporary, (Get-Location).Path, $env:USERPROFILE)) {
        $Volume = [IO.Path]::GetPathRoot($Directory)
        if ($Volume -match '^[A-Za-z]:' -and [IO.DriveInfo]::new($Volume).AvailableFreeSpace -lt $MinimumBytes) {
            throw 'Falta espacio para preparar el entorno. Libera espacio y volve a intentar.'
        }
    }
    $Archive = Join-Path $Temporary 'uv.zip'
    $Url = "https://github.com/astral-sh/uv/releases/download/$Version/uv-x86_64-pc-windows-msvc.zip"
    Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile $Archive
    if ((Get-FileHash -LiteralPath $Archive -Algorithm SHA256).Hash -ne $Checksum) {
        throw 'La descarga de uv no coincide con la huella esperada.'
    }
    Expand-Archive -LiteralPath $Archive -DestinationPath $Temporary
    $Tool = Join-Path $Temporary 'uv.exe'
    $env:UV_NO_CONFIG = '1'
    $Python = '.venv\Scripts\python.exe'
    if (-not (Test-Path $Python)) {
        & $Tool venv --managed-python --python 3.13.18 .venv
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el entorno local.' }
    }
    & $Tool pip install --python $Python --require-hashes -r .agents/requisitos.txt
    if ($LASTEXITCODE -ne 0) { throw 'No se pudieron preparar las dependencias.' }
    & $Python -B .agents/scripts/comprobar.py
    if ($LASTEXITCODE -ne 0) { throw 'El proyecto no supero la comprobacion inicial.' }
} finally {
    $env:UV_NO_CONFIG = $PreviousConfig
    if ($null -ne $PreparationLock) { $PreparationLock.Dispose() }
    Pop-Location
    if (Test-Path -LiteralPath $Temporary) { Remove-Item -LiteralPath $Temporary -Recurse -Force }
}
