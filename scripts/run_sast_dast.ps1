<#
.SYNOPSIS
    Comandos SAST (SonarQube) y DAST (OWASP ZAP Baseline) para BuildCorp Eva 4.
.DESCRIPTION
    Ejecuta primero SonarQube local con Docker y analiza backend/,
    luego ejecuta OWASP ZAP Baseline contra la URL desplegada.
#>
param(
    [string]$TargetUrl = "http://127.0.0.1:8000/api/health/",
    [string]$SonarToken = ""
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Evidencias = Join-Path $Root "docs\evidencias"
New-Item -ItemType Directory -Force -Path $Evidencias | Out-Null

Write-Host "=== 1. SAST con SonarQube ===" -ForegroundColor Cyan
Write-Host "Si aún no has levantado SonarQube local, ejecuta:"
Write-Host "  docker run -d --name sonarqube -p 9000:9000 sonarqube:community"
Write-Host "Luego abre http://localhost:9000 (admin/admin), genera un token y pásalo con -SonarToken."

if ($SonarToken -ne "") {
    docker run --rm `
        -e SONAR_HOST_URL="http://host.docker.internal:9000" `
        -e SONAR_TOKEN="$SonarToken" `
        -v "$Root\backend:/usr/src" `
        sonarsource/sonar-scanner-cli
} else {
    Write-Host "Omitiendo sonar-scanner porque no se indicó -SonarToken." -ForegroundColor Yellow
}

Write-Host "`n=== 2. DAST con OWASP ZAP Baseline ===" -ForegroundColor Cyan
docker run --rm `
    -v "${Evidencias}:/zap/wrk:rw" `
    -t ghcr.io/zaproxy/zaproxy:stable `
    zap-baseline.py -t $TargetUrl -r zap_report.html -J zap_report.json -I

Write-Host "`nReportes guardados en: $Evidencias" -ForegroundColor Green
