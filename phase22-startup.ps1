param([ValidateSet('Install','Uninstall','Status')][string]$Action = 'Install')
& (Join-Path $PSScriptRoot 'paperdesk-startup.ps1') -Task phase22 -Action $Action
