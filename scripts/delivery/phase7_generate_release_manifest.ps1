Param(
  [string]$ProjectRoot = ".",
  [string]$ArtifactsRoot = "artifacts/offline",
  [string]$OutputJson = "artifacts/offline/manifest/release-manifest.json",
  [string]$OutputCsv = "artifacts/offline/manifest/release-manifest.csv",
  [string]$Version = "aria-v2-offline"
)

$ErrorActionPreference = "Stop"

function Get-FileRecord([string]$base, [System.IO.FileInfo]$file) {
  $hash = (Get-FileHash $file.FullName -Algorithm SHA256).Hash.ToLower()
  $relative = $file.FullName.Substring($base.Length).TrimStart('\', '/').Replace('\', '/')
  [PSCustomObject]@{
    version = $Version
    relative_path = $relative
    size_bytes = $file.Length
    sha256 = $hash
    generated_at_utc = (Get-Date).ToUniversalTime().ToString("o")
  }
}

$root = (Resolve-Path $ProjectRoot).Path
$artifactPath = Join-Path $root $ArtifactsRoot

if (-not (Test-Path $artifactPath)) {
  throw "Artifacts root not found: $artifactPath"
}

$manifestDir = Split-Path -Parent (Join-Path $root $OutputJson)
New-Item -ItemType Directory -Force -Path $manifestDir | Out-Null

$files = Get-ChildItem -Path $artifactPath -Recurse -File | Sort-Object FullName
$records = @()
foreach ($file in $files) {
  $records += Get-FileRecord -base $artifactPath -file $file
}

$jsonPath = Join-Path $root $OutputJson
$csvPath = Join-Path $root $OutputCsv

$records | ConvertTo-Json -Depth 5 | Out-File -Encoding utf8 $jsonPath
$records | Export-Csv -NoTypeInformation -Encoding utf8 $csvPath

Write-Host "Release manifests generated:" -ForegroundColor Green
Write-Host " - $jsonPath"
Write-Host " - $csvPath"
