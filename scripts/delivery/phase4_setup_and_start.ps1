Param(
  [string]$ProjectRoot = ".",
  [string]$ComposeFile = "docker/docker-compose.offline.yml",
  [string]$DockerImagesDir = "artifacts/offline/docker-images",
  [string]$OllamaBaseUrl = "http://localhost:11434",
  [string]$RequiredModelPrefix = "llama3",
  [switch]$SkipImageLoad
)

$ErrorActionPreference = "Stop"

function Write-Step([string]$message) {
  Write-Host ""
  Write-Host ("==> {0}" -f $message) -ForegroundColor Cyan
}

function Wait-Http([string]$url, [int]$retries = 30, [int]$delaySeconds = 2) {
  for ($i = 1; $i -le $retries; $i++) {
    try {
      $null = Invoke-RestMethod -Uri $url -Method Get -TimeoutSec 5
      return $true
    } catch {
      Start-Sleep -Seconds $delaySeconds
    }
  }
  return $false
}

$root = (Resolve-Path $ProjectRoot).Path
$composePath = Join-Path $root $ComposeFile
$imagesPath = Join-Path $root $DockerImagesDir

if (-not (Test-Path $composePath)) {
  throw "Compose file not found: $composePath"
}

Write-Step "Running Phase 4 preflight"
powershell -ExecutionPolicy Bypass -File (Join-Path $root "scripts/delivery/phase4_preflight.ps1") `
  -ProjectRoot $root `
  -OllamaBaseUrl $OllamaBaseUrl `
  -RequiredModelPrefix $RequiredModelPrefix

if (-not $SkipImageLoad) {
  Write-Step "Loading offline Docker images (if archives are present)"
  $imageArchives = @(
    "backend.tar",
    "frontend.tar",
    "postgres.tar",
    "redis.tar"
  )

  foreach ($archive in $imageArchives) {
    $archivePath = Join-Path $imagesPath $archive
    if (Test-Path $archivePath) {
      Write-Host "Loading $archive ..."
      docker load -i $archivePath | Out-Null
    } else {
      Write-Host "Archive not found (skip): $archivePath" -ForegroundColor Yellow
    }
  }
}

Write-Step "Starting ARIA v2 docker stack"
docker compose -f $composePath up -d

Write-Step "Running database migrations"
docker exec aria_v2_backend alembic upgrade head

Write-Step "Waiting for backend health"
if (-not (Wait-Http -url "http://localhost:8000/health" -retries 40 -delaySeconds 2)) {
  throw "Backend health endpoint did not become ready: http://localhost:8000/health"
}

Write-Step "Waiting for frontend reachability"
if (-not (Wait-Http -url "http://localhost:3000" -retries 40 -delaySeconds 2)) {
  throw "Frontend endpoint did not become ready: http://localhost:3000"
}

Write-Host ""
Write-Host "ARIA v2 is ready." -ForegroundColor Green
Write-Host "Frontend: http://localhost:3000"
Write-Host "Backend API: http://localhost:8000"
Write-Host "Backend Health: http://localhost:8000/health"
