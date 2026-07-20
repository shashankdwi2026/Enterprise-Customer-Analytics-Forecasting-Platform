$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$env:PYTHONPATH = $ProjectRoot
Set-Location $ProjectRoot

& $Python -m streamlit run app\streamlit_app.py
