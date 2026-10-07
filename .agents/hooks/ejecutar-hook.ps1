# Lanzador de hooks .sh en Windows para agentes que no ejecutan los comandos con bash (por ejemplo, Codex).
# Busca el bash.exe que trae Git para Windows (git ya es requisito del proyecto) y le pasa el script del hook.
# No usa el bash.exe de C:\Windows\System32, que corresponde a WSL y no ve las rutas de Windows del proyecto.
# Uso: powershell -NoProfile -ExecutionPolicy Bypass -File .agents/hooks/ejecutar-hook.ps1 <nombre-del-hook.sh> [argumentos del hook...]
param(
    [Parameter(Mandatory = $true, Position = 0)][string]$HookScriptName,
    [Parameter(ValueFromRemainingArguments = $true)][string[]]$HookArguments = @()
)

$ErrorActionPreference = 'Stop'
$HooksDirectory = $PSScriptRoot

function Find-GitBash {
    $gitCommand = Get-Command git -ErrorAction SilentlyContinue
    if (-not $gitCommand) { return $null }
    $candidateRoots = @()
    # "git --exec-path" siempre está en <Git>\mingw64\libexec\git-core (o <Git>\usr\libexec\git-core):
    # subiendo tres niveles se llega a la raíz de la instalación, sin importar desde qué git.exe se llame.
    $execPath = (& $gitCommand.Source --exec-path 2>$null)
    if ($execPath) {
        $candidateRoots += (Split-Path -Parent (Split-Path -Parent (Split-Path -Parent ($execPath -replace '/', '\'))))
    }
    # Respaldo: git.exe en <Git>\cmd\ o <Git>\bin\.
    $candidateRoots += (Split-Path -Parent (Split-Path -Parent $gitCommand.Source))
    foreach ($root in $candidateRoots) {
        foreach ($relativePath in @('bin\bash.exe', 'usr\bin\bash.exe')) {
            $bashPath = Join-Path $root $relativePath
            if (Test-Path $bashPath) { return $bashPath }
        }
    }
    return $null
}

# Salida en UTF-8 para que los mensajes con tildes lleguen bien al agente.
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)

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
# Reenvía al script la entrada del agente (el JSON del evento, por ejemplo el comando de un PreToolUse).
# Solo se lee si stdin está redirigido: en una consola interactiva ReadToEnd esperaría para siempre.
if ([Console]::IsInputRedirected) {
    $hookInput = [Console]::In.ReadToEnd()
    $OutputEncoding = [System.Text.UTF8Encoding]::new($false)
    $hookInput | & $bash $hookScript @HookArguments
} else {
    & $bash $hookScript @HookArguments
}
exit 0
