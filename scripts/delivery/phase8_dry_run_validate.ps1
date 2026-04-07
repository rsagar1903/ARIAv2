Param(
  [string]$ProjectRoot = ".",
  [string]$ComposeFile = "docker/docker-compose.offline.yml",
  [string]$KnowledgeBasePath = "backend/data/knowledge_base/rig_fault_logs.xlsx",
  [string]$ReportPath = "docs/reports/DRY_RUN_REPORT.md"
)

$ErrorActionPreference = "Stop"

function Test-Step([string]$name, [scriptblock]$action) {
  try {
    & $action | Out-Null
    return [PSCustomObject]@{ Step = $name; Status = "PASS"; Detail = "" }
  } catch {
    return [PSCustomObject]@{ Step = $name; Status = "FAIL"; Detail = $_.Exception.Message }
  }
}

$root = (Resolve-Path $ProjectRoot).Path
$composePath = Join-Path $root $ComposeFile
$kbPath = Join-Path $root $KnowledgeBasePath
$reportFull = Join-Path $root $ReportPath
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $reportFull) | Out-Null

$results = @()
$results += Test-Step "Docker command available" { Get-Command docker -ErrorAction Stop }
$results += Test-Step "Docker daemon running" { docker info }
$results += Test-Step "Docker compose file exists" {
  if (-not (Test-Path $composePath)) { throw "Missing compose file: $composePath" }
}
$results += Test-Step "Knowledge base file exists" {
  if (-not (Test-Path $kbPath)) { throw "Missing KB file: $kbPath" }
}
$results += Test-Step "Ollama reachable" { Invoke-RestMethod -Uri "http://localhost:11434/api/tags" -Method Get -TimeoutSec 10 }
$results += Test-Step "Backend health endpoint responds" { Invoke-RestMethod -Uri "http://localhost:8000/health" -Method Get -TimeoutSec 5 }
$results += Test-Step "Frontend endpoint responds" { Invoke-WebRequest -Uri "http://localhost:3000" -Method Get -TimeoutSec 5 }

$passCount = ($results | Where-Object { $_.Status -eq "PASS" }).Count
$failCount = ($results | Where-Object { $_.Status -eq "FAIL" }).Count

$lines = @()
$lines += "# ARIA v2 Dry-Run Validation Report"
$lines += ""
$lines += "- Generated at (UTC): $((Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ'))"
$lines += ('- Project root: `' + $root + '`')
$lines += ('- Compose file: `' + $ComposeFile + '`')
$lines += ('- Knowledge base path: `' + $KnowledgeBasePath + '`')
$lines += ""
$lines += "## Summary"
$lines += ""
$lines += "- PASS: $passCount"
$lines += "- FAIL: $failCount"
$lines += ""
$lines += "## Checks"
$lines += ""
foreach ($r in $results) {
  if ($r.Status -eq "PASS") {
    $lines += "- [PASS] $($r.Step)"
  } else {
    $lines += "- [FAIL] $($r.Step) : $($r.Detail)"
  }
}

$lines | Out-File -Encoding utf8 $reportFull
Write-Host "Dry-run report written to: $reportFull" -ForegroundColor Green
if ($failCount -gt 0) {
  Write-Host "Dry-run has failures. Review report before signoff." -ForegroundColor Yellow
}
