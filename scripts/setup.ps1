# Prepara el entorno para generar PDF en Windows: Python, pip, entorno virtual .venv y dependencias.
# Si falta Python, lo instala con winget. Se puede ejecutar varias veces sin efectos adversos.
$ErrorActionPreference = 'Stop'

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$VenvPath = Join-Path $ProjectRoot '.venv'
$VenvPython = Join-Path $VenvPath 'Scripts\python.exe'
$RequirementsPath = Join-Path $ProjectRoot 'requirements.txt'
$MinimumPythonVersion = [version]'3.10'
$WingetPythonPackageId = 'Python.Python.3.12'

function Invoke-Checked {
    param([string]$Executable, [string[]]$Arguments, [string]$Operation)
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "setup.ps1: falló '$Operation' (comando: $Executable $($Arguments -join ' '); código de salida $LASTEXITCODE)."
    }
}

function Update-SessionPath {
    $machinePath = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    $env:Path = "$machinePath;$userPath"
}

function Find-Python {
    # El alias "python" de Microsoft Store devuelve error sin Python real: se descarta por el código de salida.
    $candidates = @(
        @{ Executable = 'py'; Arguments = @('-3') },
        @{ Executable = 'python'; Arguments = @() },
        @{ Executable = 'python3'; Arguments = @() }
    )
    foreach ($candidate in $candidates) {
        $command = Get-Command $candidate.Executable -ErrorAction SilentlyContinue
        if (-not $command) { continue }
        $versionArguments = $candidate.Arguments + @('-c', 'import sys; print("%d.%d" % sys.version_info[:2])')
        $versionText = & $command.Source @versionArguments 2>$null
        if ($LASTEXITCODE -eq 0 -and $versionText -and ([version]$versionText -ge $MinimumPythonVersion)) {
            return @{ Executable = $command.Source; Arguments = $candidate.Arguments }
        }
    }
    return $null
}

$python = Find-Python
if (-not $python) {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        throw "setup.ps1: no se encontró Python $MinimumPythonVersion o superior ni winget para instalarlo. Instalar Python desde https://www.python.org/downloads/ y volver a ejecutar."
    }
    Write-Host "Python $MinimumPythonVersion o superior no encontrado. Instalando $WingetPythonPackageId con winget..."
    Invoke-Checked 'winget' @('install', '--id', $WingetPythonPackageId, '--exact', '--silent', '--accept-package-agreements', '--accept-source-agreements') 'instalar Python con winget'
    Update-SessionPath
    $python = Find-Python
    if (-not $python) {
        throw "setup.ps1: winget instaló $WingetPythonPackageId pero Python sigue sin estar en PATH. Abrir una terminal nueva y volver a ejecutar."
    }
}

if (-not (Test-Path $VenvPython)) {
    Write-Host "Creando el entorno virtual en $VenvPath..."
    Invoke-Checked $python.Executable ($python.Arguments + @('-m', 'venv', $VenvPath)) 'crear el entorno virtual'
}

Invoke-Checked $VenvPython @('-m', 'ensurepip', '--upgrade') 'asegurar pip en el entorno virtual'
Invoke-Checked $VenvPython @('-m', 'pip', 'install', '--upgrade', 'pip') 'actualizar pip'
Invoke-Checked $VenvPython @('-m', 'pip', 'install', '-r', $RequirementsPath) 'instalar dependencias de requirements.txt'
Invoke-Checked $VenvPython @('-c', 'import pymupdf, markdown; print("Entorno listo: PyMuPDF", pymupdf.VersionBind, "- Markdown", markdown.__version__)') 'verificar las dependencias'
