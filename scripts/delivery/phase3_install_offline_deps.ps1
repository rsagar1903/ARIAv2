Param(
  [string]$ProjectRoot = ".",
  [switch]$InstallHostPythonDeps,
  [switch]$InstallFrontendNodeModules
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
$dockerImagesDir = Join-Path $offlineRoot "docker-images"

if (-not (Test-Path $offlineRoot)) {
  throw "Offline artifact directory not found: $offlineRoot"
}

if (Test-Path $dockerImagesDir) {
  Write-Step "Loading Docker runtime images"
  $imageFiles = @("backend.tar", "frontend.tar", "postgres.tar", "redis.tar")
  foreach ($file in $imageFiles) {
    $path = Join-Path $dockerImagesDir $file
    if (Test-Path $path) {
      docker load -i $path
    } else {
      Write-Host "Skipping missing image archive: $path" -ForegroundColor Yellow
    }
  }
}

if ($InstallHostPythonDeps) {
  Write-Step "Installing backend Python dependencies from local wheelhouse"
  if (-not (Test-Path $wheelhouseDir)) {
    throw "Wheelhouse directory not found: $wheelhouseDir"
  }

  $venvPath = Join-Path $root "backend/.venv"
  if (-not (Test-Path $venvPath)) {
    python -m venv $venvPath
  }

  $pip = Join-Path $venvPath "Scripts/pip.exe"
  & $pip install --no-index --find-links $wheelhouseDir -r (Join-Path $root "backend/requirements.txt")
}

if ($InstallFrontendNodeModules) {
  Write-Step "Installing frontend node modules from local npm cache"
  if (-not (Test-Path $npmCacheDir)) {
    throw "npm cache directory not found: $npmCacheDir"
  }

  Push-Location (Join-Path $root "frontend")
  try {
    npm ci --offline --cache $npmCacheDir
  } finally {
    Pop-Location
  }
}

Write-Host ""
Write-Host "Offline dependency install completed." -ForegroundColor Green
