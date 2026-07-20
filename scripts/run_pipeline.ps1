$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$env:PYTHONPATH = $ProjectRoot
Set-Location $ProjectRoot

& $Python src\pipelines\generate_customer_support.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $Python src\audit_generated_data.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $Python src\features\build_gold_layer.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $Python src\models\train_models.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "Pipeline complete. Gold datasets are in data\gold and model outputs are in outputs\models."
