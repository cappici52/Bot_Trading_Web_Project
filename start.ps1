param([switch]$Setup, [switch]$Phase15, [switch]$Phase16, [switch]$Phase17, [switch]$Phase18, [switch]$Phase19, [switch]$Phase20, [switch]$Phase21, [switch]$Phase22, [switch]$Phase23, [switch]$Phase24, [switch]$Phase25, [switch]$Phase26, [switch]$Phase27, [switch]$Phase28, [switch]$Phase29, [switch]$Phase30, [switch]$Phase35, [switch]$Phase98)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (@($Phase15,$Phase16,$Phase17,$Phase18,$Phase19,$Phase20,$Phase21,$Phase22,$Phase23,$Phase24,$Phase25,$Phase26,$Phase27,$Phase28,$Phase29,$Phase30,$Phase35,$Phase98 | Where-Object { $_.IsPresent }).Count -gt 1) { throw 'Choose one study per launcher.' }

function Invoke-Step {
    param([string]$Program, [string[]]$Arguments)
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program failed with exit code $LASTEXITCODE." }
}

$python = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
if (!(Test-Path -LiteralPath $python)) {
    if (Get-Command py.exe -ErrorAction SilentlyContinue) {
        Invoke-Step 'py.exe' @('-3', '-m', 'venv', '.venv')
    } elseif (Get-Command python.exe -ErrorAction SilentlyContinue) {
        Invoke-Step 'python.exe' @('-m', 'venv', '.venv')
    } else {
        throw 'Install Python 3.12 or later and retry.'
    }
}
& $python -c 'import sys; sys.exit(sys.version_info < (3, 12))'
if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 or later is required.' }
if ($Setup -or !(Test-Path -LiteralPath '.venv/paper-desk-installed')) {
    Invoke-Step $python @('-m', 'pip', 'install', '-r', 'requirements.txt', '-c', 'requirements.lock')
    New-Item -ItemType File -Force -Path '.venv/paper-desk-installed' | Out-Null
}

if ($Phase16 -and ($Setup -or !(Test-Path '.venv/Lib/site-packages/lightgbm'))) {
    Invoke-Step $python @('-m','pip','install','-r','requirements-experiment.txt','-c','requirements.lock')
}
Push-Location -LiteralPath 'web'
try {
    if ($Setup -or !(Test-Path -LiteralPath 'node_modules/.package-lock.json')) {
        Invoke-Step 'npm.cmd' @('ci', '--no-audit', '--no-fund')
    }
    Invoke-Step 'npm.cmd' @('run', 'build')
} finally {
    Pop-Location
}

if ($Phase98) {
    Write-Host 'Open http://127.0.0.1:8799/ in your browser.'
    Invoke-Step $python @('-m','server.phase98')
    return
}
if ($Phase35) {
    Write-Host 'Open http://127.0.0.1:8798/ in your browser.'
    Invoke-Step $python @('-m','server.phase35')
    return
}
if ($Phase30) {
    Write-Host 'Open http://127.0.0.1:8793/ in your browser.'
    Invoke-Step $python @('-m','server.phase30')
    return
}
if ($Phase29) {
    Write-Host 'Open http://127.0.0.1:8792/ in your browser.'
    Invoke-Step $python @('-m','server.phase29')
    return
}
if ($Phase28) {
    & $python -c 'import psutil'
    if ($LASTEXITCODE -ne 0) { Invoke-Step $python @('-m','pip','install','-r','requirements-phase28.txt','-c','requirements.lock') }
    Write-Host 'Open http://127.0.0.1:8791/ in your browser.'
    Invoke-Step $python @('-m','server.phase28')
    return
}
if ($Phase27) {
    Write-Host 'Open http://127.0.0.1:8790/ in your browser.'
    Invoke-Step $python @('-m','server.phase27')
    return
}
if ($Phase26) {
    & $python -c 'import xgboost,lightgbm,sklearn'
    if ($LASTEXITCODE -ne 0) { Invoke-Step $python @('-m','pip','install','-r','requirements-phase25.txt','-c','requirements.lock') }
    Write-Host 'Open http://127.0.0.1:8789/ in your browser.'
    Invoke-Step $python @('-m','server.phase26')
    return
}
if ($Phase25) {
    & $python -c 'import xgboost,lightgbm,sklearn'
    if ($LASTEXITCODE -ne 0) { Invoke-Step $python @('-m','pip','install','-r','requirements-phase25.txt','-c','requirements.lock') }
    Write-Host 'Open http://127.0.0.1:8788/ in your browser.'
    Invoke-Step $python @('-m','server.phase25')
    return
}
if ($Phase24) {
    Write-Host 'Open http://127.0.0.1:8787/ in your browser.'
    Invoke-Step $python @('-m','server.phase24')
    return
}
if ($Phase23) {
    Write-Host 'Open http://127.0.0.1:8786/ in your browser.'
    Invoke-Step $python @('-m','server.phase23')
    return
}
if ($Phase22) {
    Write-Host 'Open http://127.0.0.1:8785/ in your browser.'
    Invoke-Step $python @('-m','server.phase22')
    return
}
if ($Phase21) {
    Write-Host 'Open http://127.0.0.1:8784/ in your browser.'
    Invoke-Step $python @('-m','server.phase21')
    return
}
if ($Phase20) {
    Write-Host 'Open http://127.0.0.1:8783/ in your browser.'
    Invoke-Step $python @('-m','server.phase20')
    return
}
if ($Phase19) {
    Write-Host 'Open http://127.0.0.1:8782/ in your browser.'
    Invoke-Step $python @('-m','server.phase19')
    return
}
if ($Phase18) {
    Write-Host 'Open http://127.0.0.1:8781/ in your browser.'
    Invoke-Step $python @('-m','server.phase18')
    return
}
if ($Phase17) {
    Write-Host 'Open http://127.0.0.1:8780/ in your browser.'
    Invoke-Step $python @('-m','server.phase17')
    return
}
if ($Phase16) {
    Write-Host 'Open http://127.0.0.1:8779/ in your browser.'
    Invoke-Step $python @('-m','server.phase16')
    return
}
$port = '8765'
$originalDb = $env:PAPER_DB
try {
    if ($Phase15) {
        $port = '8778'
        $env:PAPER_DB = Join-Path $PSScriptRoot 'data/phase15.sqlite3'
    }
    Write-Host "Open http://127.0.0.1:$port/ in your browser."
    Invoke-Step $python @('-m', 'uvicorn', 'server.main:app', '--host', '127.0.0.1', '--port', $port, '--no-access-log')
} finally {
    $env:PAPER_DB = $originalDb
}
