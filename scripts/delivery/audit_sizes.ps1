Param(
  [string]$Root = ".",
  [int]$Top = 40
)

$ErrorActionPreference = "Stop"

$excludeRegex = "\\(node_modules|\.git|dist|__pycache__|\.venv)\\"

$files = Get-ChildItem -Path $Root -Recurse -File |
  Where-Object { $_.FullName -notmatch $excludeRegex } |
  Sort-Object Length -Descending |
  Select-Object -First $Top FullName, Length

Write-Host "Top $Top files by size (excluding node_modules/.git/dist/__pycache__/.venv):"
$files | ForEach-Object {
  $mb = [math]::Round($_.Length / 1MB, 2)
  Write-Host ("{0} MB`t{1}" -f $mb, $_.FullName)
}
