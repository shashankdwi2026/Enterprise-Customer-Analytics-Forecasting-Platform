$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$env:PYTHONPATH = $ProjectRoot
Set-Location $ProjectRoot

& $Python src\pipelines\run_silver_etl.py
