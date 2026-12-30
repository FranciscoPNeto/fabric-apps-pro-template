<#
.SYNOPSIS
    Gera um Fabric App padrão (genérico) dentro de app/ com base em model-metadata.json.

.EXAMPLE
    .\scripts\generate-generic-app.ps1

.EXAMPLE
    .\scripts\generate-generic-app.ps1 -Force -Open
#>

[CmdletBinding()]
param(
    [switch]$Force,
    [switch]$Open
)

$ErrorActionPreference = "Stop"

$ProjectDir = Split-Path -Parent $PSScriptRoot
$Generator = Join-Path $PSScriptRoot "generate_generic_app.py"
$AppDir = Join-Path $ProjectDir "app"
$IndexHtml = Join-Path $AppDir "index.html"

if (-not (Test-Path $Generator)) {
    throw "Gerador não encontrado em: $Generator"
}

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw "Python não encontrado no PATH. Instale Python 3 para gerar o aplicativo padrão."
}

$pyArgs = @($Generator, "--project-dir", $ProjectDir)
if ($Force) {
    $pyArgs += "--force"
}

Write-Host "[..] Gerando Fabric App padrão (genérico)..." -ForegroundColor Cyan
& python @pyArgs

if ($LASTEXITCODE -ne 0) {
    throw "Falha ao gerar o aplicativo padrão (exit code: $LASTEXITCODE)."
}

Write-Host ""
Write-Host "Como visualizar localmente:" -ForegroundColor Yellow
Write-Host "  1. Duplo clique em: $IndexHtml"
Write-Host "  2. Ou servidor local: python -m http.server 8080 -d `"$AppDir`""
Write-Host ""
Write-Host "Próximo passo - publicar no Power BI Pro via terminal:" -ForegroundColor Yellow
Write-Host "  .\scripts\deploy-fabric-app.ps1" -ForegroundColor White
Write-Host ""
Write-Host "Dica: para criar uma versão personalizada em paralelo (em app-personalizado/)," -ForegroundColor DarkGray
Write-Host "      peça ao seu agente de IA para ler PROMPT.md, MODEL_METADATA.md e standards/." -ForegroundColor DarkGray

if ($Open -and (Test-Path $IndexHtml)) {
    Start-Process $IndexHtml
}
