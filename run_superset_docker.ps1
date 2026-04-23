$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$composeFile = Join-Path $projectRoot 'docker-compose.superset.yml'

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Error 'Docker CLI not found. Install Docker Desktop, then reopen PowerShell and rerun this script.'
    exit 1
}

Set-Location $projectRoot

Write-Host 'Starting Superset with Docker Compose...'
docker compose -f $composeFile up -d

if ($LASTEXITCODE -ne 0) {
    Write-Error 'Failed to start Docker Compose stack. Ensure Docker Desktop is running.'
    exit $LASTEXITCODE
}

Write-Host 'Superset Docker URL: http://127.0.0.1:8090/login/?next=%2Fsuperset%2Fwelcome%2F'
Write-Host 'Username: admin'
Write-Host 'Password: admin123'
