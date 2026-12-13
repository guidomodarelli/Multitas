# Exclusivo del ejecutor de ensayo. Cada proceso trabaja en el perfil real de su cuenta.
param([string]$Action, [string]$Account, [string]$Other)
$ErrorActionPreference = 'Stop'
try {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    if ($identity.Name.Split('\')[-1] -ne $Account) { throw 'La identidad no coincide.' }
    $profileKey = "HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\ProfileList\"
    $env:USERPROFILE = (Get-ItemProperty ($profileKey + $identity.User.Value)).ProfileImagePath
    $otherSid = ([Security.Principal.NTAccount]"$env:COMPUTERNAME\$Other").Translate([Security.Principal.SecurityIdentifier])
    $otherHome = (Get-ItemProperty ($profileKey + $otherSid.Value)).ProfileImagePath
    if ((Split-Path -Leaf $env:USERPROFILE) -ne $Account -or (Split-Path -Leaf $otherHome) -ne $Other) {
        throw 'El ensayo necesita dos perfiles independientes.'
    }
    $env:HOME = $env:USERPROFILE
    $env:LOCALAPPDATA = Join-Path $env:USERPROFILE 'AppData\Local'
    $env:APPDATA = Join-Path $env:USERPROFILE 'AppData\Roaming'
    $env:TEMP = Join-Path $env:LOCALAPPDATA 'Temp'
    $env:TMP = $env:TEMP
    $env:UV_PYTHON_INSTALL_DIR = Join-Path $env:LOCALAPPDATA 'python-ensayo'
    $env:UV_CACHE_DIR = Join-Path $env:LOCALAPPDATA 'cache-ensayo'
    $env:PATH = "$env:SystemRoot\system32;$env:SystemRoot;$PSHOME"
    New-Item -ItemType Directory -Force -Path $env:TEMP | Out-Null
    $project = Join-Path $env:USERPROFILE 'Proyecto'
    $marker = '.multitas\datos\juzgados\prueba.txt'
    $original = Join-Path $env:USERPROFILE $marker
    if ($Action -eq 'preparar') {
        if (Test-Path $original) { throw 'El perfil no esta vacio.' }
        Expand-Archive -LiteralPath "$PSScriptRoot\entrega.zip" -DestinationPath $project
        $root = Get-ChildItem -Directory -Path $project
        Push-Location -LiteralPath $root.FullName
        try {
            cmd.exe /d /c .agents\scripts\preparar.cmd
            if ($LASTEXITCODE -ne 0) { throw 'Fallo la preparacion del perfil privado.' }
        } finally {
            Pop-Location
        }
        [IO.File]::WriteAllText($original, $Account)
    } else {
        if ([IO.File]::ReadAllText($original) -ne $Account) { throw 'Falta el documento propio.' }
        try {
            $null = [IO.File]::ReadAllText((Join-Path $otherHome $marker))
            throw 'La cuenta pudo leer el documento ajeno.'
        } catch [UnauthorizedAccessException] {
            Write-Output 'ENSAYO: Lectura cruzada denegada.'
        }
    }
} catch {
    [Console]::Error.WriteLine("ENSAYO: $Action, linea $($_.InvocationInfo.ScriptLineNumber), $($_.Exception.GetType().Name) $($_.Exception.Message)")
    exit 1
}
