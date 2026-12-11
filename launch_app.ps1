$ErrorActionPreference = "Continue"

Set-Location $PSScriptRoot

$python = Join-Path $PSScriptRoot ".venv_app\Scripts\python.exe"

if (-not (Test-Path $python)) {
    throw "Application environment not found."
}

if (-not (Test-Path ".\app\main.py")) {
    throw "Application entry point is not implemented yet."
}

New-Item -ItemType Directory -Force ".\logs" | Out-Null

$timestamp = Get-Date -Format "yyyy-MM-dd_HH-mm-ss"
$log = ".\logs\ISL_APP_$timestamp.txt"

& $python -X faulthandler -u -m app.main 2>&1 |
    Tee-Object -FilePath $log

$code = $LASTEXITCODE

Write-Host "Application exit code: $code"
Write-Host "Log: $log"

exit $code
