$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$composeFile = Join-Path $projectRoot 'docker-compose.metabase.yml'

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Error 'Docker CLI not found. Install Docker Desktop, then reopen PowerShell and rerun this script.'
    exit 1
}

Set-Location $projectRoot

Write-Host 'Starting Metabase with Docker Compose...'
docker compose -f $composeFile up -d

if ($LASTEXITCODE -ne 0) {
    Write-Error 'Failed to start Docker Compose stack. Ensure Docker Desktop is running.'
    exit $LASTEXITCODE
}

Write-Host 'Metabase URL: http://127.0.0.1:8091'
Write-Host 'After first login, connect to your sales DB with:'
Write-Host 'Host=host.docker.internal Port=5432 Database=sales User=postgres Password=123456'
