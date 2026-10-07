# Lanzador de hooks .sh en Windows para agentes que no ejecutan los comandos con bash (por ejemplo, Codex).
# Busca el bash.exe que trae Git para Windows (git ya es requisito del proyecto) y le pasa el script del hook.
# No usa el bash.exe de C:\Windows\System32, que corresponde a WSL y no ve las rutas de Windows del proyecto.
# Uso: powershell -NoProfile -ExecutionPolicy Bypass -File .agents/hooks/ejecutar-hook.ps1 <nombre-del-hook.sh>
param([Parameter(Mandatory = $true)][string]$HookScriptName)

$ErrorActionPreference = 'Stop'
$HooksDirectory = $PSScriptRoot

function Find-GitBash {
    $gitCommand = Get-Command git -ErrorAction SilentlyContinue
    if (-not $gitCommand) { return $null }
    # git.exe vive en <Git>\cmd\ o <Git>\bin\; bash.exe vive en <Git>\bin\.
    $gitRoot = Split-Path -Parent (Split-Path -Parent $gitCommand.Source)
    $bashPath = Join-Path $gitRoot 'bin\bash.exe'
    if (Test-Path $bashPath) { return $bashPath }
    return $null
}

$hookScript = Join-Path $HooksDirectory $HookScriptName
if (-not (Test-Path $hookScript)) {
    # Sin JSON válido el agente lo ignora; se informa como mensaje para el usuario.
    Write-Output ('{"systemMessage":"ejecutar-hook.ps1: no existe el hook ' + $HookScriptName + ' en .agents/hooks/."}')
    exit 0
}
$bash = Find-GitBash
if (-not $bash) {
    Write-Output '{"systemMessage":"ejecutar-hook.ps1: no se encontró el bash de Git para Windows; el hook no se ejecutó. Instalar Git para Windows."}'
    exit 0
}
& $bash $hookScript
exit 0
