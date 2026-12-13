# Solo en la máquina efímera de GitHub. Las dos cuentas son locales, sin privilegios.
$ErrorActionPreference = 'Stop'
if ($env:RUNNER_ENVIRONMENT -ne 'github-hosted' -or $env:RUNNER_OS -ne 'Windows' -or $env:GITHUB_ACTIONS -ne 'true') {
    throw 'Esta prueba requiere un ejecutor de Windows descartable de GitHub'
}
# Preparar el perfil real sin necesitar una sesión gráfica interactiva.
Add-Type -TypeDefinition @'
using System.Runtime.InteropServices;
using System.Text;
public static class TrialProfile {
    [DllImport("userenv.dll", CharSet = CharSet.Unicode, ExactSpelling = true)]
    public static extern int CreateProfile(string sid, string name, StringBuilder path, uint size);
}
'@
$group = Get-LocalGroup -SID 'S-1-5-32-545'
$identifier = [guid]::NewGuid().ToString('N').Substring(0, 10)
$accounts = @("ActasA$identifier", "ActasB$identifier")
$stage = Join-Path $env:PUBLIC "Actas-$identifier"
$created = @()
$profiles = @{}
try {
    New-Item -ItemType Directory -Path $stage | Out-Null
    Copy-Item (Join-Path $env:RUNNER_TEMP "$env:ZIP_PROJECT.zip") -Destination "$stage\entrega.zip"
    Copy-Item "$PSScriptRoot\cuenta-zip.ps1" -Destination $stage
    foreach ($account in $accounts) {
        $secret = ConvertTo-SecureString ("Aa1!" + [guid]::NewGuid().ToString('N')) -AsPlainText -Force
        $user = New-LocalUser -Name $account -Password $secret -AccountExpires (Get-Date).AddHours(1)
        $created += $user
        if ($user.SID -notin (Get-LocalGroupMember -Group $group).SID) {
            Add-LocalGroupMember -Group $group -Member $user
        }
        $profilePath = [System.Text.StringBuilder]::new(260)
        $result = [TrialProfile]::CreateProfile($user.SID.Value, $account, $profilePath, $profilePath.Capacity)
        if ($result -ne 0) { throw "No se pudo inicializar el perfil descartable (HRESULT $result)" }
        $profiles[$account] = [pscredential]::new("$env:COMPUTERNAME\$account", $secret)
    }
    foreach ($action in 'preparar', 'comprobar') {
        foreach ($index in 0, 1) {
            $account = $accounts[$index]
            $other = $accounts[1 - $index]
            $diagnostic = Join-Path $env:RUNNER_TEMP "error-$action-$index.txt"
            $process = Start-Process -FilePath "$PSHOME\pwsh.exe" -WorkingDirectory $stage `
                -ArgumentList "-NoProfile -NonInteractive -File cuenta-zip.ps1 $action $account $other" -Credential $profiles[$account] `
                -LoadUserProfile -PassThru -Wait -RedirectStandardError $diagnostic
            if ($process.ExitCode -ne 0) {
                Get-Content $diagnostic | Where-Object { $_ -match '^ENSAYO:|^[A-Za-z]+Error:' } |
                    ForEach-Object { ($_ -replace [regex]::Escape($account), 'prueba') -replace '([A-Z]:\\).*', '[ruta omitida]' }
                throw "No se pudo completar $action en el perfil $index (código $($process.ExitCode))"
            }
            Write-Output "Perfil $index completó $action"
        }
    }
} finally {
    foreach ($user in $created) {
        Remove-LocalUser -SID $user.SID
    }
}
