$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$backupDir = Join-Path $projectRoot "backups"
New-Item -ItemType Directory -Force -Path $backupDir | Out-Null

$timestamp = Get-Date -Format "yyyyMMdd-HHmmss"
$backupFile = Join-Path $backupDir "homelab-$timestamp.sql"

docker compose exec -T db pg_dump -U homelab -d homelab > $backupFile

Write-Host "Backup saved to $backupFile"
