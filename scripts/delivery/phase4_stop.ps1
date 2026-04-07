Param(
  [string]$ProjectRoot = ".",
  [string]$ComposeFile = "docker/docker-compose.offline.yml"
)

$ErrorActionPreference = "Stop"

$root = (Resolve-Path $ProjectRoot).Path
$composePath = Join-Path $root $ComposeFile

if (-not (Test-Path $composePath)) {
  throw "Compose file not found: $composePath"
}

Write-Host "Stopping ARIA v2 stack..." -ForegroundColor Cyan
docker compose -f $composePath down
Write-Host "Stopped." -ForegroundColor Green
