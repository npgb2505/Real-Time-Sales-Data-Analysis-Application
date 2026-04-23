$ErrorActionPreference = 'Continue'
$PSNativeCommandUseErrorActionPreference = $false

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$env:SUPERSET_CONFIG_PATH = Join-Path $projectRoot 'superset_config.py'
$env:SUPERSET_HOME = Join-Path $projectRoot '.superset'
$env:SUPERSET_POSTGRES_URI = 'postgresql+psycopg2://postgres:123456@localhost:5432/sales'
$supersetPort = 8089

Set-Location $projectRoot

$supersetExe = 'D:\UNIVERSITY\BDTOOLS\.venv-superset\Scripts\superset.exe'
$pythonExe = 'D:\UNIVERSITY\BDTOOLS\.venv-superset\Scripts\python.exe'

& $supersetExe db upgrade
& $supersetExe init

# Ensure a known local admin account exists and has a predictable password.
& $supersetExe fab reset-password --username admin --password admin123 2>$null
if ($LASTEXITCODE -ne 0) {
	& $supersetExe fab create-admin --username admin --firstname Superset --lastname Admin --email admin@local.dev --password admin123
}

Write-Host 'Superset login: username=admin password=admin123'

& $pythonExe (Join-Path $projectRoot 'bootstrap_superset_sales_dashboard.py')
Write-Host "Superset URL: http://127.0.0.1:$supersetPort"
& $supersetExe run -p $supersetPort --with-threads