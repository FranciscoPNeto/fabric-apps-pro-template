<#
.SYNOPSIS
    Executa todos os testes automatizados independentes do Fabric.
#>

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $PSScriptRoot
Push-Location $RootDir
try {
    Write-Host "=== 1. UTF-8 BOM + Parser PowerShell ===" -ForegroundColor Cyan
    $utf8Bom = New-Object System.Text.UTF8Encoding($true)
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    $ps1Files = @(
        "scripts\new-fabric-app-pro.ps1",
        "_template-pro\scripts\generate-generic-app.ps1",
        "_template-pro\scripts\deploy-fabric-app.ps1",
        "tests\run-tests.ps1"
    )
    foreach ($f in $ps1Files) {
        $full = (Resolve-Path $f).Path
        $bytes = [System.IO.File]::ReadAllBytes($full)
        $hasBom = ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF)
        if (-not $hasBom) {
            throw "Arquivo .ps1 sem UTF-8 BOM: $f"
        }
        $tokens = $null; $errors = $null
        [void][System.Management.Automation.Language.Parser]::ParseFile($full, [ref]$tokens, [ref]$errors)
        if ($errors.Count -gt 0) {
            throw "Erro de parse em ${f}: $($errors | Out-String)"
        }
        Write-Host "[OK] $f (UTF-8 BOM, 0 erros)" -ForegroundColor Green
    }

    # Validação de versão fixada do Rayfin (sem @latest)
    $deployContent = Get-Content -Path "_template-pro\scripts\deploy-fabric-app.ps1" -Raw -Encoding UTF8
    if ($deployContent -match '@microsoft/rayfin@latest') {
        throw "deploy-fabric-app.ps1 não deve usar @microsoft/rayfin@latest!"
    }
    if ($deployContent -notmatch '@microsoft/rayfin@2\.2\.0') {
        throw "deploy-fabric-app.ps1 deve fixar @microsoft/rayfin@2.2.0!"
    }
    Write-Host "[OK] Versionamento Rayfin fixado em 2.2.0 (sem @latest)" -ForegroundColor Green

    Write-Host "=== 2. Testes unitários Python ===" -ForegroundColor Cyan
    & python -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { throw "Testes Python falharam!" }

    Write-Host "=== 3. Smoke tests PowerShell (new-fabric-app-pro, generate, deploy -DryRun) ===" -ForegroundColor Cyan
    $tmp = Join-Path $env:TEMP "fabric-template-tests"
    if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
    New-Item -ItemType Directory -Path "$tmp\single\demo.SemanticModel\definition\tables" -Force | Out-Null
    Set-Content -Path "$tmp\single\demo.pbip" -Encoding UTF8 -Value '{"version":"1.0"}'
    Set-Content -Path "$tmp\single\demo.SemanticModel\definition\model.tmdl" -Encoding UTF8 -Value "model Model`n    culture: pt-BR"
    Set-Content -Path "$tmp\single\demo.SemanticModel\definition\tables\fato_vendas.tmdl" -Encoding UTF8 -Value "table fato_vendas`n    measure 'Receita' = SUM(fato_vendas[valor])`n    column valor`n        dataType: double`n    partition fato_vendas = m`n        mode: import"

    # 3a. Ambiguity rejection
    New-Item -ItemType Directory -Path "$tmp\multi\a.SemanticModel", "$tmp\multi\b.SemanticModel" -Force | Out-Null
    $ambigRejected = $false
    try {
        & .\scripts\new-fabric-app-pro.ps1 -Name "tmp-ambig" -WorkspaceName "ws" -ModelPath "$tmp\multi" -Force | Out-Null
    } catch {
        if ($_.Exception.Message -match "Múltiplos modelos") { $ambigRejected = $true }
    }
    if (-not $ambigRejected) { throw "new-fabric-app-pro.ps1 deveria rejeitar pasta com múltiplos modelos!" }
    Write-Host "[OK] Rejeição de múltiplos modelos validada" -ForegroundColor Green

    # 3b. Scaffold + Generate + DryRun (default, EnablePostgres, SkipPostgres, conflict)
    $appName = "tmp-unit-test-app"
    try {
        & .\scripts\new-fabric-app-pro.ps1 -Name $appName -WorkspaceName "ws-teste" -ModelPath "$tmp\single\demo.pbip" -GenerateGeneric -Force | Out-Null
        if (-not (Test-Path "apps\$appName\app\rayfin-app\frontend\App.tsx")) {
            throw "Bundle rayfin-app não foi gerado!"
        }
        $dryRunOut = (& ".\apps\$appName\scripts\deploy-fabric-app.ps1" -DryRun 6>&1 | Out-String)
        if ($dryRunOut -notmatch '@microsoft/rayfin@2\.2\.0') {
            throw "Saída de deploy-fabric-app.ps1 -DryRun deve exibir @microsoft/rayfin@2.2.0!"
        }
        & ".\apps\$appName\scripts\deploy-fabric-app.ps1" -DryRun -EnablePostgres | Out-Null
        & ".\apps\$appName\scripts\deploy-fabric-app.ps1" -DryRun -SkipPostgres -ConnectSemanticModel | Out-Null

        $conflictRejected = $false
        try {
            & ".\apps\$appName\scripts\deploy-fabric-app.ps1" -DryRun -EnablePostgres -SkipPostgres | Out-Null
        } catch {
            $conflictRejected = $true
        }
        if (-not $conflictRejected) { throw "deploy-fabric-app.ps1 deveria rejeitar -EnablePostgres e -SkipPostgres juntos!" }
        Write-Host "[OK] Fluxo new -> generate -> deploy (-DryRun / Postgres flags) validado" -ForegroundColor Green
    } finally {
        if (Test-Path "apps\$appName") { Remove-Item "apps\$appName" -Recurse -Force }
        if (Test-Path $tmp) { Remove-Item $tmp -Recurse -Force }
    }

    Write-Host "=== TODOS OS TESTES AUTOMATIZADOS PASSARAM ===" -ForegroundColor Green
} finally {
    Pop-Location
}
