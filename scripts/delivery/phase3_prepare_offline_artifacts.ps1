Param(
  [string]$ProjectRoot = ".",
  [switch]$SkipDockerImages,
  [switch]$SkipPythonWheelhouse,
  [switch]$SkipFrontendCache,
  [switch]$SkipFrontendDist
)

$ErrorActionPreference = "Stop"

function Write-Step([string]$message) {
  Write-Host ""
  Write-Host ("==> {0}" -f $message) -ForegroundColor Cyan
}

$root = (Resolve-Path $ProjectRoot).Path
$offlineRoot = Join-Path $root "artifacts/offline"
$wheelhouseDir = Join-Path $offlineRoot "python-wheelhouse"
$npmCacheDir = Join-Path $offlineRoot "npm-cache"
$frontendDistDir = Join-Path $offlineRoot "frontend-dist"
$dockerImagesDir = Join-Path $offlineRoot "docker-images"
$manifestDir = Join-Path $offlineRoot "manifest"

New-Item -ItemType Directory -Force -Path $wheelhouseDir, $npmCacheDir, $frontendDistDir, $dockerImagesDir, $manifestDir | Out-Null

if (-not $SkipPythonWheelhouse) {
  Write-Step "Preparing offline Python wheelhouse via Docker"
  docker run --rm `
    -v "${root}/backend:/src" `
    -v "${wheelhouseDir}:/wheelhouse" `
    python:3.11-slim `
    bash -lc "pip install --upgrade pip wheel setuptools && pip download -r /src/requirements.txt -d /wheelhouse"
}

if (-not $SkipFrontendCache) {
  Write-Step "Preparing offline npm cache"
  Push-Location (Join-Path $root "frontend")
  try {
    npm ci --cache $npmCacheDir
  } finally {
    Pop-Location
  }
}

if (-not $SkipFrontendDist) {
  Write-Step "Building frontend dist bundle"
  Push-Location (Join-Path $root "frontend")
  try {
    npm run build
    if (Test-Path $frontendDistDir) {
      Remove-Item -Recurse -Force $frontendDistDir
    }
    Copy-Item -Recurse -Force (Join-Path (Get-Location) "dist") $frontendDistDir
  } finally {
    Pop-Location
  }
}

if (-not $SkipDockerImages) {
  Write-Step "Building and exporting Docker images for offline runtime"
  docker build -t aria-v2-backend:latest -f (Join-Path $root "backend/Dockerfile") (Join-Path $root "backend")
  docker build -t aria-v2-frontend:latest -f (Join-Path $root "frontend/Dockerfile") (Join-Path $root "frontend")
  docker pull postgres:15-alpine
  docker pull redis:7-alpine
  docker tag postgres:15-alpine aria-v2-postgres:latest
  docker tag redis:7-alpine aria-v2-redis:latest

  docker save -o (Join-Path $dockerImagesDir "backend.tar") aria-v2-backend:latest
  docker save -o (Join-Path $dockerImagesDir "frontend.tar") aria-v2-frontend:latest
  docker save -o (Join-Path $dockerImagesDir "postgres.tar") aria-v2-postgres:latest
  docker save -o (Join-Path $dockerImagesDir "redis.tar") aria-v2-redis:latest
}

Write-Step "Generating SHA256 manifest"
$manifestPath = Join-Path $manifestDir "checksums.sha256.txt"
if (Test-Path $manifestPath) {
  Remove-Item -Force $manifestPath
}

Get-ChildItem -Recurse -File $offlineRoot | ForEach-Object {
  $hash = (Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLower()
  $relative = $_.FullName.Substring($offlineRoot.Length).TrimStart('\', '/').Replace('\', '/')
  "$hash  $relative" | Out-File -FilePath $manifestPath -Append -Encoding ascii
}

Write-Host ""
Write-Host "Offline artifacts prepared under: $offlineRoot" -ForegroundColor Green
Write-Host "Checksum manifest: $manifestPath" -ForegroundColor Green
