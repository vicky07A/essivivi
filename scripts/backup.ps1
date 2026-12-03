param(
    [string]$Output = "backup_$(Get-Date -Format 'yyyyMMdd_HHmmss').dump",
    [string]$Database = "essivivi",
    [string]$User = "essivivi"
)

$ErrorActionPreference = "Stop"

Write-Host "Sauvegarde de la base '$Database' vers '$Output'..."
cmd /c "docker compose exec -T db pg_dump -U $User -d $Database -Fc > `"$Output`""

if ($LASTEXITCODE -ne 0) {
    throw "La sauvegarde a échoué."
}

Write-Host "Sauvegarde terminée : $Output"
