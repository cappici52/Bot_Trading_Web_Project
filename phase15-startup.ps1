param([ValidateSet('Install','Uninstall','Status')][string]$Action = 'Install')
$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\pythonw.exe'
$link = Join-Path ([Environment]::GetFolderPath('Startup')) 'Paper Desk Phase 15.lnk'
$arguments = '-m server.phase15_start'
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($link)
$exists = Test-Path -LiteralPath $link
if ($exists -and ($shortcut.TargetPath -ne $python -or $shortcut.Arguments -ne $arguments -or $shortcut.WorkingDirectory -ne $PSScriptRoot)) {
    throw 'A different shortcut already uses this name.'
}
if ($Action -eq 'Status') {
    if ($exists) { Write-Host "Enabled at sign-in. $link" } else { Write-Host 'Disabled' }
    return
}
if ($Action -eq 'Uninstall') {
    if ($exists) { Remove-Item -LiteralPath $link }
    return
}
foreach ($file in @($python, (Join-Path $PSScriptRoot 'web\dist\index.html'), (Join-Path $PSScriptRoot 'data\phase15.sqlite3'))) {
    if (!(Test-Path -LiteralPath $file -PathType Leaf)) { throw 'Run start.ps1 -Phase15 first.' }
}
$shortcut.TargetPath = $python
$shortcut.Arguments = $arguments
$shortcut.WorkingDirectory = $PSScriptRoot
$shortcut.Description = 'Start local Paper Desk Phase 15 on port 8778 at Windows sign-in'
$shortcut.Save()
Write-Host "Enabled at sign-in. $link"
