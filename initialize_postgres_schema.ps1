$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

$env:POSTGRES_HOST = 'localhost'
$env:POSTGRES_USER = 'postgres'
$env:POSTGRES_PASSWORD = '123456'

& 'D:\UNIVERSITY\BDTOOLS\.venv\Scripts\python.exe' (Join-Path $projectRoot 'create_db_schema.py')