<#
.SYNOPSIS
    Prepara, sincroniza e publica o Fabric App (Power BI Pro) no Rayfin 100% via terminal.

.EXAMPLE
    .\scripts\deploy-fabric-app.ps1

.EXAMPLE
    .\scripts\deploy-fabric-app.ps1 -SourceFolder "app-personalizado"

.EXAMPLE
    .\scripts\deploy-fabric-app.ps1 -DryRun

.EXAMPLE
    .\scripts\deploy-fabric-app.ps1 -DevOnly
#>

[CmdletBinding()]
param(
    [string]$SourceFolder = "app",

    [string]$RayfinAppName = "",

    [string]$WorkspaceName = "",

    [switch]$SkipPostgres,

    [switch]$DevOnly,

    [switch]$DryRun
)

$ErrorActionPreference = "Stop"

$ProjectDir = Split-Path -Parent $PSScriptRoot
$AppConfigPath = Join-Path $ProjectDir "app-config.json"

$AppConfig = $null
if (Test-Path $AppConfigPath) {
    $rawCfg = Get-Content -Path $AppConfigPath -Raw -Encoding UTF8
    $AppConfig = $rawCfg | ConvertFrom-Json
}

$LicenseMode = if ($AppConfig -and -not [string]::IsNullOrWhiteSpace($AppConfig.licenseMode)) {
    [string]$AppConfig.licenseMode
} else {
    "Power BI Pro"
}

if ([string]::IsNullOrWhiteSpace($RayfinAppName)) {
    if ($AppConfig -and -not [string]::IsNullOrWhiteSpace($AppConfig.semanticModelName)) {
        $RayfinAppName = [string]$AppConfig.semanticModelName
    } elseif ($AppConfig -and -not [string]::IsNullOrWhiteSpace($AppConfig.appName)) {
        $RayfinAppName = [string]$AppConfig.appName
    } else {
        $RayfinAppName = Split-Path -Leaf $ProjectDir
    }
}

if ([string]::IsNullOrWhiteSpace($WorkspaceName)) {
    if ($AppConfig -and -not [string]::IsNullOrWhiteSpace($AppConfig.workspaceName)) {
        $WorkspaceName = [string]$AppConfig.workspaceName
    }
}

if (-not $DryRun) {
    while ([string]::IsNullOrWhiteSpace($WorkspaceName)) {
        $WorkspaceName = (Read-Host "Informe o nome exato do Workspace no Power BI").Trim()
        if ([string]::IsNullOrWhiteSpace($WorkspaceName)) {
            Write-Warning "O nome do workspace no Power BI é obrigatório."
        }
    }
}

$SourcePath = Join-Path $ProjectDir $SourceFolder
$SourceIndex = Join-Path $SourcePath "index.html"

if (-not (Test-Path $SourcePath) -or -not (Test-Path $SourceIndex)) {
    throw (
        "Pasta de origem '$SourcePath' não encontrada ou sem index.html.`n" +
        "  • Caminho Terminal: execute .\scripts\generate-generic-app.ps1`n" +
        "  • Caminho Agente  : peça ao seu agente de IA para construir o app em '$SourceFolder'."
    )
}

$DeployRoot = Join-Path $ProjectDir "deploy"
$RayfinDir = Join-Path $DeployRoot $RayfinAppName
$PostgresStatus = if ($SkipPostgres) { "desabilitado (-SkipPostgres)" } else { "habilitado (dialect: postgresql)" }

if ($DryRun) {
    Write-Host "==================================================================" -ForegroundColor Cyan
    Write-Host " DRY RUN — DEPLOY FABRIC APP (NENHUMA ALTERAÇÃO FEITA)" -ForegroundColor Cyan
    Write-Host "==================================================================" -ForegroundColor Cyan
    Write-Host "  Projeto           : $ProjectDir"
    Write-Host "  Pasta do frontend : $SourcePath"
    Write-Host "  Rayfin App        : $RayfinAppName"
    Write-Host "  Workspace         : $(if ($WorkspaceName) { $WorkspaceName } else { '(será solicitado)' })"
    Write-Host "  Modo de licença   : $LicenseMode"
    Write-Host "  PostgreSQL        : $PostgresStatus"
    Write-Host "  Diretório Rayfin  : $RayfinDir"
    Write-Host "  Modo de execução  : $(if ($DevOnly) { 'DevOnly (npm run dev)' } else { 'Deploy (npm run build:fabric + npm run rayfin:up)' })"
    Write-Host ""
    Write-Host "Comandos previstos:" -ForegroundColor Yellow
    if (-not (Test-Path $RayfinDir)) {
        Write-Host "  1. npm create @microsoft/rayfin@latest -- `"$RayfinAppName`" --template blankapp --workspace `"$WorkspaceName`""
    } else {
        Write-Host "  1. (Projeto Rayfin já existe em $RayfinDir)"
    }
    Write-Host "  2. Sincronizar $SourceFolder -> packages\frontend (index.html + public\)"
    Write-Host "  3. Ajustar rayfin\rayfin.yml (data: $PostgresStatus; storage/functions desabilitados no modo Power BI Pro)"
    if ($DevOnly) {
        Write-Host "  4. npm run dev"
    } else {
        Write-Host "  4. npm run build:fabric"
        Write-Host "  5. npm run rayfin:up"
    }
    Write-Host "==================================================================" -ForegroundColor Cyan
    return
}

# Verifica pré-requisitos Node.js / npm
if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
    throw "Node.js não encontrado no PATH. Instale Node.js >= 22 para criar e publicar com o Rayfin."
}
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw "npm não encontrado no PATH. Instale Node.js >= 22 para continuar."
}

$nodeVerRaw = (& node -v).Trim()
if ($nodeVerRaw -match '^v(\d+)\.') {
    $nodeMajor = [int]$Matches[1]
    if ($nodeMajor -lt 22) {
        Write-Warning "Node.js detectado: $nodeVerRaw. O Rayfin recomenda Node.js >= 22."
    }
}

# 1. Cria projeto Rayfin se ainda não existir
if (-not (Test-Path $RayfinDir)) {
    New-Item -ItemType Directory -Path $DeployRoot -Force | Out-Null
    Write-Host "[..] Criando projeto Rayfin '$RayfinAppName' no workspace '$WorkspaceName'..." -ForegroundColor Cyan
    Push-Location $DeployRoot
    try {
        & npm create "@microsoft/rayfin@latest" -- $RayfinAppName --template blankapp --workspace $WorkspaceName
        if ($LASTEXITCODE -ne 0) {
            throw "Falha ao criar projeto Rayfin (exit code: $LASTEXITCODE)."
        }
    } finally {
        Pop-Location
    }
} else {
    Write-Host "[OK] Projeto Rayfin existente reutilizado: $RayfinDir" -ForegroundColor Green
}

# 2. Sincroniza o frontend para packages/frontend
$FrontendDir = Join-Path $RayfinDir "packages\frontend"
$PublicDir = Join-Path $FrontendDir "public"
if (-not (Test-Path $FrontendDir)) {
    throw "Estrutura esperada não encontrada: $FrontendDir"
}
New-Item -ItemType Directory -Path $PublicDir -Force | Out-Null

Copy-Item -Path $SourceIndex -Destination (Join-Path $FrontendDir "index.html") -Force

$SkipItems = @("index.html", "README.md", "sql", ".gitkeep")
Get-ChildItem -Path $SourcePath -Force | Where-Object {
    $SkipItems -notcontains $_.Name
} | ForEach-Object {
    Copy-Item -Path $_.FullName -Destination $PublicDir -Recurse -Force
}
Write-Host "[OK] Frontend sincronizado de '$SourceFolder' para '$FrontendDir'." -ForegroundColor Green

# 3. Ajusta rayfin/rayfin.yml de forma idempotente para Power BI Pro
$RayfinYmlPath = Join-Path $RayfinDir "rayfin\rayfin.yml"
if (Test-Path $RayfinYmlPath) {
    $lines = Get-Content -Path $RayfinYmlPath -Encoding UTF8
    $newLines = New-Object System.Collections.Generic.List[string]
    $inServices = $false
    $currentSection = ""
    $dataDialectWritten = $false
    $dataEnabledWritten = $false
    $sectionIndent = ""

    function Flush-DataDialect {
        if ($currentSection -eq "data" -and -not $SkipPostgres -and -not $dataDialectWritten) {
            $newLines.Add("    dialect: postgresql")
        }
    }

    foreach ($line in $lines) {
        if ($line -match '^services:\s*$') {
            $inServices = $true
            $currentSection = ""
            $newLines.Add($line)
            continue
        }

        if ($inServices -and $line -match '^\S') {
            Flush-DataDialect
            $inServices = $false
            $currentSection = ""
            $newLines.Add($line)
            continue
        }

        if ($inServices -and $line -match '^  ([a-zA-Z0-9_-]+):\s*$') {
            Flush-DataDialect
            $currentSection = $Matches[1]
            $dataDialectWritten = $false
            $dataEnabledWritten = $false
            $newLines.Add($line)
            continue
        }

        if ($inServices -and $currentSection -eq "data" -and -not $SkipPostgres) {
            if ($line -match '^(\s+)enabled:\s*(true|false)\s*$') {
                $sectionIndent = $Matches[1]
                $newLines.Add("${sectionIndent}enabled: true")
                $dataEnabledWritten = $true
                continue
            }
            if ($line -match '^(\s+)dialect:\s*.*$') {
                $sectionIndent = $Matches[1]
                $newLines.Add("${sectionIndent}dialect: postgresql")
                $dataDialectWritten = $true
                continue
            }
        }

        if ($inServices -and $LicenseMode -eq "Power BI Pro" -and ($currentSection -eq "storage" -or $currentSection -eq "functions")) {
            if ($line -match '^(\s+)enabled:\s*(true|false)\s*$') {
                $newLines.Add("$($Matches[1])enabled: false")
                continue
            }
        }

        $newLines.Add($line)
    }

    Flush-DataDialect

    [System.IO.File]::WriteAllText($RayfinYmlPath, ($newLines -join "`n") + "`n", (New-Object System.Text.UTF8Encoding($false)))
    Write-Host "[OK] rayfin.yml atualizado (PostgreSQL: $PostgresStatus; modo: $LicenseMode)." -ForegroundColor Green
} else {
    Write-Warning "Arquivo rayfin.yml não encontrado em: $RayfinYmlPath"
}

# 4. Executa dev ou build + deploy
Push-Location $RayfinDir
try {
    if ($DevOnly) {
        Write-Host "[..] Iniciando ambiente local (npm run dev)..." -ForegroundColor Cyan
        & npm run dev
        if ($LASTEXITCODE -ne 0) {
            throw "Falha ao executar npm run dev (exit code: $LASTEXITCODE)."
        }
    } else {
        Write-Host "[..] Gerando build de produção (npm run build:fabric)..." -ForegroundColor Cyan
        & npm run build:fabric
        if ($LASTEXITCODE -ne 0) {
            throw "Falha no build (npm run build:fabric, exit code: $LASTEXITCODE)."
        }

        Write-Host "[..] Publicando Fabric App (npm run rayfin:up)..." -ForegroundColor Cyan
        & npm run rayfin:up
        if ($LASTEXITCODE -ne 0) {
            throw "Falha no deploy (npm run rayfin:up, exit code: $LASTEXITCODE)."
        }
    }
} finally {
    Pop-Location
}

if (-not $DevOnly) {
    $SchemaFile = Join-Path $SourcePath "sql\schema.sql"
    Write-Host ""
    Write-Host "==================================================================" -ForegroundColor Cyan
    Write-Host " DEPLOY CONCLUÍDO — PRÓXIMOS PASSOS NO POWER BI" -ForegroundColor Cyan
    Write-Host "==================================================================" -ForegroundColor Cyan
    Write-Host "  1. Abra o workspace '$WorkspaceName' em https://app.powerbi.com"
    Write-Host "  2. Clique no item '$RayfinAppName' (tipo Aplicativo)"
    if (-not $SkipPostgres) {
        Write-Host "  3. Vá em 'Banco de dados' para confirmar o PostgreSQL associado"
        if (Test-Path $SchemaFile) {
            Write-Host "     e execute o script: $SchemaFile"
        }
    }
    Write-Host "  4. Vá em 'Conectores' e conecte ao modelo semântico com autenticação delegada."
    Write-Host "  5. Valide os itens em: $(Join-Path $ProjectDir 'standards\deploy-checklist.md')"
    Write-Host "==================================================================" -ForegroundColor Cyan
}
