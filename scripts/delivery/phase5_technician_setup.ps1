Param(
  [string]$ProjectRoot = ".",
  [string]$KnowledgeBasePath = "backend/data/knowledge_base/rig_fault_logs.xlsx",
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

$root = (Resolve-Path $ProjectRoot).Path
$kbFullPath = Join-Path $root $KnowledgeBasePath
$kbDir = Split-Path -Parent $kbFullPath
$dockerEnv = Join-Path $root "docker/.env"
$dockerEnvExample = Join-Path $root "docker/.env.example"
$composePath = Join-Path $root $ComposeFile

Write-Step "Validating technician setup inputs"
if (-not (Test-Path $composePath)) {
  throw "Compose file not found: $composePath"
}

if (-not (Test-Path $kbDir)) {
  New-Item -ItemType Directory -Force -Path $kbDir | Out-Null
  Write-Host "Created knowledge base folder: $kbDir" -ForegroundColor Yellow
}

if (-not (Test-Path $kbFullPath)) {
  throw "Knowledge base file missing. Place org Excel file here: $kbFullPath"
}

Write-Host "Knowledge base file found: $kbFullPath" -ForegroundColor Green

if (-not (Test-Path $dockerEnv)) {
  if (Test-Path $dockerEnvExample) {
    Copy-Item -Force $dockerEnvExample $dockerEnv
    Write-Host "Created docker/.env from docker/.env.example" -ForegroundColor Yellow
  } else {
    @"
POSTGRES_USER=postgres
POSTGRES_PASSWORD=sagar
POSTGRES_DB=rig_system_dev
DATABASE_URL=postgresql://postgres:sagar@postgres:5432/rig_system_dev
SECRET_KEY=change-this-secret-key-in-production
REDIS_URL=redis://redis:6379/0
OLLAMA_BASE_URL=http://host.docker.internal:11434
OLLAMA_MODEL=llama3:8b
DEBUG=false
ENVIRONMENT=production
CHROMADB_PATH=/app/data/chromadb
KNOWLEDGE_BASE_PATH=/app/data/knowledge_base/rig_fault_logs.xlsx
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
"@ | Out-File -Encoding ascii -FilePath $dockerEnv
    Write-Host "Created docker/.env with default production-safe template." -ForegroundColor Yellow
  }
}

Write-Step "Checking offline image archive folder"
$imagesPath = Join-Path $root $DockerImagesDir
if (-not (Test-Path $imagesPath)) {
  Write-Host "Offline image folder not found: $imagesPath" -ForegroundColor Yellow
  Write-Host "Proceeding anyway. This is fine if images are already loaded in local Docker." -ForegroundColor Yellow
}

Write-Step "Starting ARIA v2 using Phase 4 workflow"
$phase4Script = Join-Path $root "scripts/delivery/phase4_setup_and_start.ps1"
$args = @(
  "-ExecutionPolicy", "Bypass",
  "-File", $phase4Script,
  "-ProjectRoot", $root,
  "-ComposeFile", $ComposeFile,
  "-DockerImagesDir", $DockerImagesDir,
  "-OllamaBaseUrl", $OllamaBaseUrl,
  "-RequiredModelPrefix", $RequiredModelPrefix
)
if ($SkipImageLoad) {
  $args += "-SkipImageLoad"
}
powershell @args

Write-Step "Startup status"
powershell -ExecutionPolicy Bypass -File (Join-Path $root "scripts/delivery/phase4_status.ps1") -ProjectRoot $root -ComposeFile $ComposeFile

Write-Host ""
Write-Host "ARIA v2 technician setup completed successfully." -ForegroundColor Green
Write-Host "Open: http://localhost:3000"
