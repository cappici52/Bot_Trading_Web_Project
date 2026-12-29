param(
    [Parameter(Mandatory)][ValidateSet('phase15','phase16','phase17','phase18','phase19','phase20','phase21','phase22','phase23','phase24','phase25','phase26','phase27','phase28','phase29','phase30','phase35','phase98','shadow')][string]$Task,
    [ValidateSet('Install','Uninstall','Status')][string]$Action = 'Install'
)
$ErrorActionPreference = 'Stop'
$legacy = Join-Path $PSScriptRoot '.venv\Scripts\pythonw.exe'
$launcher = Join-Path $PSScriptRoot 'paperdesk_windowless.py'
if ($Task -eq 'phase15') {
    $name = 'Paper Desk Phase 15'
    $oldArgs = '-m server.phase15_start'
} elseif ($Task -eq 'phase16') {
    $name = 'Paper Desk Phase 16'
    $oldArgs = '-m server.phase16'
} elseif ($Task -eq 'phase98') {
    $name = 'Paper Desk Phase 98'
    $oldArgs = '-m server.phase98'
} elseif ($Task -eq 'phase35') {
    $name = 'Paper Desk Phase 35'
    $oldArgs = '-m server.phase35'
} elseif ($Task -eq 'phase30') {
    $name = 'Paper Desk Phase 30'
    $oldArgs = '-m server.phase30'
} elseif ($Task -eq 'phase29') {
    $name = 'Paper Desk Phase 29'
    $oldArgs = '-m server.phase29'
} elseif ($Task -eq 'phase28') {
    $name = 'Paper Desk Phase 28'
    $oldArgs = '-m server.phase28'
} elseif ($Task -eq 'phase27') {
    $name = 'Paper Desk Phase 27'
    $oldArgs = '-m server.phase27'
} elseif ($Task -eq 'phase26') {
    $name = 'Paper Desk Phase 26'
    $oldArgs = '-m server.phase26'
} elseif ($Task -eq 'phase25') {
    $name = 'Paper Desk Phase 25'
    $oldArgs = '-m server.phase25'
} elseif ($Task -eq 'phase24') {
    $name = 'Paper Desk Phase 24'
    $oldArgs = '-m server.phase24'
} elseif ($Task -eq 'phase23') {
    $name = 'Paper Desk Phase 23'
    $oldArgs = '-m server.phase23'
} elseif ($Task -eq 'phase22') {
    $name = 'Paper Desk Phase 22'
    $oldArgs = '-m server.phase22'
} elseif ($Task -eq 'phase21') {
    $name = 'Paper Desk Phase 21'
    $oldArgs = '-m server.phase21'
} elseif ($Task -eq 'phase20') {
    $name = 'Paper Desk Phase 20'
    $oldArgs = '-m server.phase20'
} elseif ($Task -eq 'phase19') {
    $name = 'Paper Desk Phase 19'
    $oldArgs = '-m server.phase19'
} elseif ($Task -eq 'phase18') {
    $name = 'Paper Desk Phase 18'
    $oldArgs = '-m server.phase18'
} elseif ($Task -eq 'phase17') {
    $name = 'Paper Desk Phase 17'
    $oldArgs = '-m server.phase17'
} else {
    $name = 'Paper Desk Shadow'
    $oldArgs = '-m server.forward_watch watch'
}
$link = Join-Path ([Environment]::GetFolderPath('Startup')) "$name.lnk"
$arguments = '-I -S "' + $launcher + '" ' + $Task
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($link)
$exists = Test-Path -LiteralPath $link
$old = $shortcut.TargetPath -eq $legacy -and $shortcut.Arguments -eq $oldArgs
$managed = $exists -and [IO.Path]::GetFileName($shortcut.TargetPath) -eq 'pythonw.exe' -and $shortcut.Arguments -eq $arguments
if ($exists -and ($shortcut.WorkingDirectory -ne $PSScriptRoot -or !($old -or $managed))) {
    throw 'A different shortcut already uses this name.'
}
if ($Action -eq 'Uninstall') {
    if ($exists) { Remove-Item -LiteralPath $link }
    return
}
if ($Action -eq 'Status' -and !$exists) { Write-Host "$name disabled"; return }
if ($Action -eq 'Status' -and $old) { Write-Host "$name legacy shortcut. Run Install to upgrade."; return }

# Some virtual environment shims named pythonw.exe are console applications.
$config = Get-Content -LiteralPath (Join-Path $PSScriptRoot '.venv\pyvenv.cfg') | Select-String '^home\s*=\s*(.+)$'
$python = Join-Path $config.Matches[0].Groups[1].Value.Trim() 'pythonw.exe'
$bytes = [IO.File]::ReadAllBytes($python)
if ([BitConverter]::ToUInt16($bytes,[BitConverter]::ToInt32($bytes,60)+92) -ne 2) {
    throw 'The base Python installation needs a Windows GUI pythonw.exe.'
}
if (!(Test-Path -LiteralPath $launcher -PathType Leaf)) { throw 'Missing Paper Desk launcher.' }
if ($Action -eq 'Status') {
    if ($shortcut.TargetPath -ne $python) { throw 'Python changed. Run Install again.' }
} else {
    if ($Task -eq 'phase15') {
        foreach ($file in 'web\dist\index.html','data\phase15.sqlite3') {
            if (!(Test-Path -LiteralPath (Join-Path $PSScriptRoot $file) -PathType Leaf)) {
                throw 'Run start.ps1 -Phase15 first.'
            }
        }
    }
    if ($Task -in @('phase16','phase17','phase18','phase19','phase20','phase21','phase22','phase23','phase24','phase25','phase26','phase27','phase28','phase29','phase30','phase35','phase98') -and !(Test-Path -LiteralPath (Join-Path $PSScriptRoot 'web\dist\index.html'))) {
        throw 'Build the web app first.'
    }
    $shortcut.TargetPath = $python
    $shortcut.Arguments = $arguments
    $shortcut.WorkingDirectory = $PSScriptRoot
    $shortcut.Description = "Start $name without a console at Windows sign-in"
    $shortcut.Save()
}
Write-Host "Enabled at sign-in without a console. $link"
