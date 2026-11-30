param([switch]$Setup)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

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

Push-Location -LiteralPath 'web'
try {
    if ($Setup -or !(Test-Path -LiteralPath 'node_modules/.package-lock.json')) {
        Invoke-Step 'npm.cmd' @('ci', '--no-audit', '--no-fund')
    }
    Invoke-Step 'npm.cmd' @('run', 'build')
} finally {
    Pop-Location
}

Write-Host 'Open http://127.0.0.1:8765 in your browser.'
Invoke-Step $python @('-m', 'uvicorn', 'server.main:app', '--host', '127.0.0.1', '--port', '8765', '--no-access-log')
