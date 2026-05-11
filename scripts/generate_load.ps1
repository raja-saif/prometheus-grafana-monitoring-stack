# Simple load-generator (PowerShell) that hits the python-app to populate metrics.
# Usage:  .\scripts\generate_load.ps1 -DurationSeconds 60
param(
  [int]$DurationSeconds = 60,
  [string]$BaseUrl = "http://localhost:8000"
)

Write-Host "Generating load against $BaseUrl for $DurationSeconds seconds..."
$end = (Get-Date).AddSeconds($DurationSeconds)
$paths = @("/", "/work", "/slow", "/work", "/health")

while ((Get-Date) -lt $end) {
  foreach ($p in $paths) {
    try { Invoke-WebRequest -UseBasicParsing -Uri "$BaseUrl$p" -TimeoutSec 5 | Out-Null } catch {}
  }
  try { Invoke-WebRequest -UseBasicParsing -Uri "$BaseUrl/error" -TimeoutSec 5 | Out-Null } catch {}
  Start-Sleep -Milliseconds 200
}

Write-Host "Done."
