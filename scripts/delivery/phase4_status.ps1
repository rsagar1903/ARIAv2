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

Write-Host "Docker compose service status:" -ForegroundColor Cyan
docker compose -f $composePath ps

Write-Host ""
Write-Host "Backend health probe:" -ForegroundColor Cyan
try {
  $health = Invoke-RestMethod -Uri "http://localhost:8000/health" -Method Get -TimeoutSec 5
  $health | ConvertTo-Json -Depth 4
} catch {
  Write-Host "Backend health endpoint is not reachable yet." -ForegroundColor Yellow
}
