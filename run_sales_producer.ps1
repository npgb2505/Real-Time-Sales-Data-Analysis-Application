$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$env:JAVA_HOME = 'D:\UNIVERSITY\BDTOOLS\bigdatatool\jdk-17.0.2'
$env:PATH = "$env:JAVA_HOME\bin;$env:PATH"

Set-Location $projectRoot

& 'D:\UNIVERSITY\BDTOOLS\.venv\Scripts\python.exe' -c "from generate_sales_data import generate_data; generate_data(delay_seconds=0.05, max_messages=5)"