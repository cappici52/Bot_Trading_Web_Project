param([ValidateSet('Install','Uninstall')][string]$Action = 'Install')
$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\pythonw.exe'
$link = Join-Path ([Environment]::GetFolderPath('Startup')) 'Paper Desk Shadow.lnk'
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($link)
if ((Test-Path -LiteralPath $link) -and ($shortcut.TargetPath -ne $python -or $shortcut.Arguments -ne '-m server.forward_watch watch')) {
    throw 'A different shortcut already uses this name.'
}
if ($Action -eq 'Uninstall') {
    if (Test-Path -LiteralPath $link) { Remove-Item -LiteralPath $link }
    return
}
if (!(Test-Path -LiteralPath $python)) { throw 'Run start.ps1 first.' }
$shortcut.TargetPath = $python
$shortcut.Arguments = '-m server.forward_watch watch'
$shortcut.WorkingDirectory = $PSScriptRoot
$shortcut.Description = 'Supervise the local Paper Desk simulated shadow study'
$shortcut.Save()
Write-Host "Enabled at user sign-in: $link"
