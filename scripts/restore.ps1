$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$backupDir = Join-Path $projectRoot "backups"

if (-not (Test-Path $backupDir)) {
    throw "No backups folder found."
}

$latestBackup = Get-ChildItem $backupDir -Filter "*.sql" | Sort-Object LastWriteTime -Descending | Select-Object -First 1

if (-not $latestBackup) {
    throw "No SQL backup files found."
}

Get-Content $latestBackup.FullName | docker compose exec -T db psql -U homelab -d homelab

Write-Host "Restore completed from $($latestBackup.Name)"
