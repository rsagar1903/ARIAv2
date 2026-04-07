Param(
  [string]$ProjectRoot = ".",
  [string]$OllamaBaseUrl = "http://localhost:11434",
  [string]$RequiredModelPrefix = "llama3"
)

$ErrorActionPreference = "Stop"

function Write-Step([string]$message) {
  Write-Host ""
  Write-Host ("==> {0}" -f $message) -ForegroundColor Cyan
}

function Assert-Command([string]$name) {
  if (-not (Get-Command $name -ErrorAction SilentlyContinue)) {
    throw "Required command not found: $name"
  }
}

Write-Step "Checking local prerequisites"
Assert-Command "docker"
Assert-Command "powershell"

docker info | Out-Null
docker compose version | Out-Null
Write-Host "Docker daemon and compose are available." -ForegroundColor Green

Write-Step "Checking Ollama availability"
try {
  $tags = Invoke-RestMethod -Uri "$OllamaBaseUrl/api/tags" -Method Get -TimeoutSec 10
} catch {
  throw "Ollama not reachable at $OllamaBaseUrl. Ensure Ollama is running on the host."
}

$models = @()
if ($tags.models) {
  $models = $tags.models | ForEach-Object { $_.name }
}

if (-not ($models | Where-Object { $_ -like "$RequiredModelPrefix*" })) {
  throw "Required model prefix '$RequiredModelPrefix' not found in Ollama. Available models: $($models -join ', ')"
}

Write-Host "Ollama is reachable and model prefix '$RequiredModelPrefix' is present." -ForegroundColor Green
Write-Host ""
Write-Host "Preflight checks passed." -ForegroundColor Green
