param(
    [Parameter(Mandatory = $true)]
    [string]$InputFile,
    [string]$Database = "essivivi",
    [string]$User = "essivivi"
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $InputFile)) {
    throw "Fichier de sauvegarde introuvable : $InputFile"
}

Write-Host "Restauration de '$InputFile' dans la base '$Database'..."
cmd /c "docker compose exec -T db pg_restore -U $User -d $Database --clean --if-exists --no-owner < `"$InputFile`""

if ($LASTEXITCODE -ne 0) {
    throw "La restauration a échoué."
}

Write-Host "Restauration terminée."
