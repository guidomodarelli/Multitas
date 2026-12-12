# Prepara el entorno para generar PDF en Windows: Python, pip, entorno virtual .venv y dependencias.
# No asume nada instalado: si falta Python, usa winget si existe y, si no, descarga el instalador oficial de python.org.
# Compatible con Windows PowerShell 5.1 (incluido en Windows) y PowerShell 7. Se puede ejecutar varias veces sin efectos adversos.
$ErrorActionPreference = 'Stop'

# Este script vive en <proyecto>/.agents/scripts/.
$AgentsRoot = Split-Path -Parent $PSScriptRoot
$ProjectRoot = Split-Path -Parent $AgentsRoot
$VenvPath = Join-Path $ProjectRoot '.venv'
$VenvPython = Join-Path $VenvPath 'Scripts\python.exe'
$RequirementsPath = Join-Path $AgentsRoot 'requirements.txt'
$MinimumPythonVersion = [version]'3.10'
$PythonInstallVersion = '3.12.10'
$WingetPythonPackageId = 'Python.Python.3.12'
$PythonDownloadBaseUrl = "https://www.python.org/ftp/python/$PythonInstallVersion"
# Ruta donde el instalador oficial deja Python cuando se instala solo para el usuario actual.
$UserPythonExecutable = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'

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

function Test-PythonVersion {
    param([string]$Executable, [string[]]$Arguments)
    # Código Python sin comillas dobles: Windows PowerShell 5.1 las elimina al pasar argumentos a programas externos.
    $versionArguments = $Arguments + @('-c', 'import sys; print(*sys.version_info[:2], sep=chr(46))')
    try { $versionText = & $Executable @versionArguments 2>$null } catch { return $false }
    return ($LASTEXITCODE -eq 0 -and $versionText -and ([version]$versionText -ge $MinimumPythonVersion))
}

function Find-Python {
    # El alias "python" de Microsoft Store devuelve error sin un Python real: se descarta por el código de salida.
    $candidates = @(
        @{ Executable = 'py'; Arguments = @('-3') },
        @{ Executable = 'python'; Arguments = @() },
        @{ Executable = 'python3'; Arguments = @() },
        @{ Executable = $UserPythonExecutable; Arguments = @() }
    )
    foreach ($candidate in $candidates) {
        $command = Get-Command $candidate.Executable -ErrorAction SilentlyContinue
        if (-not $command) { continue }
        if (Test-PythonVersion $command.Source $candidate.Arguments) {
            return @{ Executable = $command.Source; Arguments = $candidate.Arguments }
        }
    }
    return $null
}

function Install-PythonWithWinget {
    Write-Host "Instalando $WingetPythonPackageId con winget..."
    & winget install --id $WingetPythonPackageId --exact --silent --scope user --accept-package-agreements --accept-source-agreements
    return ($LASTEXITCODE -eq 0)
}

function Install-PythonFromPythonOrg {
    $architectureSuffix = if ($env:PROCESSOR_ARCHITECTURE -eq 'ARM64') { 'arm64' } else { 'amd64' }
    $installerName = "python-$PythonInstallVersion-$architectureSuffix.exe"
    $installerUrl = "$PythonDownloadBaseUrl/$installerName"
    $installerPath = Join-Path $env:TEMP $installerName
    Write-Host "Descargando el instalador oficial de Python desde $installerUrl..."
    # Windows PowerShell 5.1 puede no negociar TLS 1.2 por defecto.
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    try {
        Invoke-WebRequest -Uri $installerUrl -OutFile $installerPath -UseBasicParsing
    } catch {
        throw "setup.ps1: no se pudo descargar $installerUrl. Revisar la conexión a internet. Detalle: $($_.Exception.Message)"
    }
    Write-Host 'Instalando Python para el usuario actual (sin permisos de administrador)...'
    $installer = Start-Process -FilePath $installerPath -ArgumentList '/quiet', 'InstallAllUsers=0', 'PrependPath=1', 'Include_pip=1', 'Include_launcher=0' -Wait -PassThru
    Remove-Item $installerPath -ErrorAction SilentlyContinue
    if ($installer.ExitCode -ne 0) {
        throw "setup.ps1: el instalador de Python $PythonInstallVersion terminó con código $($installer.ExitCode)."
    }
}

$python = Find-Python
if (-not $python) {
    Write-Host "No se encontró Python $MinimumPythonVersion o superior."
    $installedWithWinget = $false
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        $installedWithWinget = Install-PythonWithWinget
    }
    if (-not $installedWithWinget) {
        Install-PythonFromPythonOrg
    }
    Update-SessionPath
    $python = Find-Python
    if (-not $python) {
        throw "setup.ps1: se instaló Python $PythonInstallVersion pero no se lo encuentra. Abrir una terminal nueva y volver a ejecutar."
    }
}

if (-not (Test-Path $VenvPython)) {
    Write-Host "Creando el entorno virtual en $VenvPath..."
    Invoke-Checked $python.Executable ($python.Arguments + @('-m', 'venv', $VenvPath)) 'crear el entorno virtual'
}

Invoke-Checked $VenvPython @('-m', 'ensurepip', '--upgrade') 'asegurar pip en el entorno virtual'
Invoke-Checked $VenvPython @('-m', 'pip', 'install', '--upgrade', 'pip') 'actualizar pip'
Invoke-Checked $VenvPython @('-m', 'pip', 'install', '-r', $RequirementsPath) 'instalar dependencias de requirements.txt'
Invoke-Checked $VenvPython @('-c', "import pymupdf, markdown; print('Entorno listo: PyMuPDF', pymupdf.VersionBind, '- Markdown', markdown.__version__)") 'verificar las dependencias'
if ($env:DESCARGOS_OCR -eq '1') {
    Invoke-Checked $VenvPython @((Join-Path $PSScriptRoot 'preparar_ocr.py')) 'preparar OCR en español'
}
