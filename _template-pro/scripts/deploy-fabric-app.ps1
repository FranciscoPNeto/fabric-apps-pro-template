<#
.SYNOPSIS
    Prepara, sincroniza e publica o Fabric App (Power BI Pro) usando a arquitetura oficial Rayfin v2.2.0.

.EXAMPLE
    .\scripts\deploy-fabric-app.ps1 -ConnectSemanticModel

.EXAMPLE
    .\scripts\deploy-fabric-app.ps1 -ConnectSemanticModel -EnablePostgres

.EXAMPLE
    .\scripts\deploy-fabric-app.ps1 -SkipPostgres

.EXAMPLE
    .\scripts\deploy-fabric-app.ps1 -SourceFolder "app-personalizado"

.EXAMPLE
    .\scripts\deploy-fabric-app.ps1 -DryRun
#>

[CmdletBinding()]
param(
    [string]$SourceFolder = "app",

    [string]$RayfinAppName = "",

    [string]$WorkspaceName = "",

    [string]$WorkspaceId = "",

    [string]$SemanticModelName = "",

    [string]$SemanticModelId = "",

    [string]$ConnectorName = "",

    [switch]$ConnectSemanticModel,

    [switch]$EnablePostgres,

    [switch]$SkipPostgres,

    [switch]$DevOnly,

    [switch]$DryRun
)

$ErrorActionPreference = "Stop"

if ($EnablePostgres -and $SkipPostgres) {
    throw "Não combine -EnablePostgres e -SkipPostgres no mesmo comando."
}

$ProjectDir = Split-Path -Parent $PSScriptRoot
$AppConfigPath = Join-Path $ProjectDir "app-config.json"
$PatchScript = Join-Path $PSScriptRoot "patch_rayfin_yml.py"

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

if ([string]::IsNullOrWhiteSpace($SemanticModelName)) {
    if ($AppConfig -and -not [string]::IsNullOrWhiteSpace($AppConfig.semanticModelName)) {
        $SemanticModelName = [string]$AppConfig.semanticModelName
    }
}

if ([string]::IsNullOrWhiteSpace($RayfinAppName)) {
    if ($AppConfig -and -not [string]::IsNullOrWhiteSpace($AppConfig.appName)) {
        $RayfinAppName = [string]$AppConfig.appName
    } elseif (-not [string]::IsNullOrWhiteSpace($SemanticModelName)) {
        $RayfinAppName = $SemanticModelName
    } else {
        $RayfinAppName = Split-Path -Leaf $ProjectDir
    }
}

if ([string]::IsNullOrWhiteSpace($WorkspaceName) -and $AppConfig -and -not [string]::IsNullOrWhiteSpace($AppConfig.workspaceName)) {
    $WorkspaceName = [string]$AppConfig.workspaceName
}

if (-not $DryRun -and [string]::IsNullOrWhiteSpace($WorkspaceId)) {
    while ([string]::IsNullOrWhiteSpace($WorkspaceName)) {
        $WorkspaceName = (Read-Host "Informe o nome exato do Workspace no Power BI").Trim()
        if ([string]::IsNullOrWhiteSpace($WorkspaceName)) {
            Write-Warning "O nome do workspace no Power BI é obrigatório."
        }
    }
}

# PostgreSQL é OPCIONAL: desabilitado por padrão (app somente leitura analítica)
$PostgresEnabled = [bool]$EnablePostgres
if ($SkipPostgres) { $PostgresEnabled = $false }

$SourcePath = Join-Path $ProjectDir $SourceFolder
$RayfinAppBundle = Join-Path $SourcePath "rayfin-app"
$IsOfficialRayfinBundle = Test-Path (Join-Path $RayfinAppBundle "frontend\App.tsx")
$SourceIndex = Join-Path $SourcePath "index.html"

if (-not $IsOfficialRayfinBundle -and -not (Test-Path $SourceIndex)) {
    throw (
        "Pasta de origem '$SourcePath' não encontrada ou inválida.`n" +
        "  • Caminho Terminal: execute .\scripts\generate-generic-app.ps1`n" +
        "  • Caminho Agente  : construa o app em '$SourceFolder' com index.html ou pacote rayfin-app/."
    )
}

if (-not $IsOfficialRayfinBundle -and ($ConnectSemanticModel -or $SemanticModelId -or $EnablePostgres)) {
    throw "A integração com modelo semântico ou PostgreSQL exige o bundle rayfin-app/ oficial. A origem estática não implementa esses serviços."
}

$DeployRoot = Join-Path $ProjectDir "deploy"
$RayfinDir = Join-Path $DeployRoot $RayfinAppName
$PostgresStatus = if ($PostgresEnabled) { "habilitado (dialect: postgresql)" } else { "desabilitado (somente leitura analítica)" }
$ModeLabel = if ($IsOfficialRayfinBundle) { "Rayfin v2.2.0 oficial (React + conector fabric-semanticmodel)" } else { "Frontend estático personalizado (index.html + public)" }

# Validação de versão do Node.js (>= 22.19.0)
$nodeWarning = ""
$nodeOk = $false
if (Get-Command node -ErrorAction SilentlyContinue) {
    $nodeVerRaw = (& node -v).Trim()
    if ($nodeVerRaw -match '^v(\d+)\.(\d+)\.(\d+)') {
        $maj = [int]$Matches[1]; $min = [int]$Matches[2]
        if ($maj -gt 22 -or ($maj -eq 22 -and $min -ge 19)) {
            $nodeOk = $true
        } else {
            $nodeWarning = "Node.js $nodeVerRaw detectado; Rayfin v2.2.0 exige Node.js >= 22.19.0."
        }
    }
} else {
    $nodeWarning = "Node.js não encontrado no PATH (exigido >= 22.19.0)."
}

if ($DryRun) {
    Write-Host "==================================================================" -ForegroundColor Cyan
    Write-Host " DRY RUN — DEPLOY FABRIC APP (NENHUMA ALTERAÇÃO FEITA)" -ForegroundColor Cyan
    Write-Host "==================================================================" -ForegroundColor Cyan
    Write-Host "  Projeto           : $ProjectDir"
    Write-Host "  Pasta de origem   : $SourcePath"
    Write-Host "  Modo de bundle    : $ModeLabel"
    Write-Host "  Rayfin App        : $RayfinAppName"
    Write-Host "  Workspace         : $(if ($WorkspaceId) { $WorkspaceId } elseif ($WorkspaceName) { $WorkspaceName } else { '(será solicitado)' })"
    Write-Host "  Modelo Semântico  : $(if ($SemanticModelName) { $SemanticModelName } else { '(não informado)' })"
    Write-Host "  Conectar modelo   : $(if ($ConnectSemanticModel -or $SemanticModelId) { 'Sim (fabric-semanticmodel, auth delegated)' } else { 'Não (manter estado atual)' })"
    Write-Host "  Modo de licença   : $LicenseMode"
    Write-Host "  PostgreSQL        : $PostgresStatus"
    Write-Host "  Diretório Rayfin  : $RayfinDir"
    Write-Host "  Execução          : $(if ($DevOnly) { 'DevOnly (npm run dev)' } else { 'Deploy (typecheck + build:fabric + rayfin up --json)' })"
    if ($nodeWarning) {
        Write-Host "  Aviso Node.js     : $nodeWarning" -ForegroundColor Yellow
    }
    Write-Host ""
    Write-Host "Ações previstas:" -ForegroundColor Yellow
    if (-not (Test-Path $RayfinDir)) {
        Write-Host "  1. npm create @microsoft/rayfin@latest -- `"$RayfinAppName`" --template blankapp --workspace `"$WorkspaceName`""
    } else {
        Write-Host "  1. Reutilizar projeto Rayfin existente em $RayfinDir"
    }
    if ($IsOfficialRayfinBundle) {
        Write-Host "  2. Instalar packs oficiais: connectors, analytics$(if ($PostgresEnabled) { ', data-modeling' })"
        Write-Host "  3. Sincronizar rayfin-app/ -> packages/frontend/src/generated/ (limpando obsoletos)"
        if ($PostgresEnabled) {
            Write-Host "  4. Registrar entidade FabricAppAction em packages/data e packages/shared"
        } else {
            Write-Host "  4. Limpar entidades de dados em packages/data e packages/shared (somente leitura)"
        }
    } else {
        Write-Host "  2. Limpar arquivos obsoletos em packages/frontend/public/ (preservando fabric-app.svg)"
        Write-Host "  3. Sincronizar $SourceFolder -> packages/frontend (index.html + public/)"
    }
    Write-Host "  5. Atualizar rayfin/rayfin.yml via patch_rayfin_yml.py (data: $PostgresStatus; Pro: storage/functions off, assetAccess: protected)"
    if ($ConnectSemanticModel -or $SemanticModelId) {
        Write-Host "  6. Resolver e registrar conector fabric-semanticmodel (executeQuery, auth: delegated)"
    }
    if ($DevOnly) {
        Write-Host "  7. npm run dev"
    } else {
        if ($IsOfficialRayfinBundle) { Write-Host "  7. npm run typecheck" }
        Write-Host "  8. npm run build:fabric"
        Write-Host "  9. npx rayfin up --json"
    }
    Write-Host "==================================================================" -ForegroundColor Cyan
    return
}

if (-not $nodeOk) {
    throw $nodeWarning
}
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw "npm não encontrado no PATH. Instale Node.js >= 22.19.0."
}
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw "Python 3 não encontrado no PATH (necessário para patch_rayfin_yml.py)."
}

# 1. Cria ou reutiliza projeto Rayfin
if (-not (Test-Path $RayfinDir)) {
    New-Item -ItemType Directory -Path $DeployRoot -Force | Out-Null
    Write-Host "[..] Criando projeto Rayfin '$RayfinAppName'..." -ForegroundColor Cyan
    Push-Location $DeployRoot
    try {
        $createArgs = @("@microsoft/rayfin@latest", "--", $RayfinAppName, "--template", "blankapp")
        if ($WorkspaceName) { $createArgs += @("--workspace", $WorkspaceName) }
        & npm create @createArgs
        if ($LASTEXITCODE -ne 0) {
            throw "Falha ao criar projeto Rayfin (exit code: $LASTEXITCODE)."
        }
    } finally {
        Pop-Location
    }
} else {
    Write-Host "[OK] Projeto Rayfin existente reutilizado: $RayfinDir" -ForegroundColor Green
}

$RayfinYmlPath = Join-Path $RayfinDir "rayfin\rayfin.yml"
$FrontendDir = Join-Path $RayfinDir "packages\frontend"
$PublicDir = Join-Path $FrontendDir "public"
if (-not (Test-Path $FrontendDir)) {
    throw "Estrutura Rayfin esperada não encontrada: $FrontendDir"
}

if ($IsOfficialRayfinBundle) {
    Push-Location $RayfinDir
    try {
        Write-Host "[..] Aplicando packs oficiais Rayfin (connectors, analytics)..." -ForegroundColor Cyan
        & npm run pack:add -- connectors
        if ($LASTEXITCODE -ne 0) { throw "Falha ao adicionar pack 'connectors'." }
        & npm run pack:add -- analytics
        if ($LASTEXITCODE -ne 0) { throw "Falha ao adicionar pack 'analytics'." }

        # Sincroniza schema de dados conforme PostgreSQL opcional
        $DataSrcDir = Join-Path $RayfinDir "packages\data\src"
        $SharedSrcDir = Join-Path $RayfinDir "packages\shared\src"
        if ($PostgresEnabled) {
            Write-Host "[..] Aplicando pack oficial 'data-modeling' (PostgreSQL)..." -ForegroundColor Cyan
            & npm run pack:add -- data-modeling
            if ($LASTEXITCODE -ne 0) { throw "Falha ao adicionar pack 'data-modeling'." }

            $starterItem = Join-Path $DataSrcDir "Item.ts"
            if (Test-Path $starterItem) { Remove-Item $starterItem -Force }

            Copy-Item (Join-Path $RayfinAppBundle "data\FabricAppAction.ts") -Destination (Join-Path $DataSrcDir "FabricAppAction.ts") -Force
            Copy-Item (Join-Path $RayfinAppBundle "data\index.ts") -Destination (Join-Path $DataSrcDir "index.ts") -Force
            Copy-Item (Join-Path $RayfinAppBundle "shared\index.ts") -Destination (Join-Path $SharedSrcDir "index.ts") -Force
        } else {
            # Remove entidades obsoletas quando PostgreSQL está desabilitado em projeto reutilizado
            foreach ($oldEnt in @("Item.ts", "FabricAppAction.ts")) {
                $p = Join-Path $DataSrcDir $oldEnt
                if (Test-Path $p) { Remove-Item $p -Force }
            }
            Copy-Item (Join-Path $RayfinAppBundle "data\index.empty.ts") -Destination (Join-Path $DataSrcDir "index.ts") -Force
            Copy-Item (Join-Path $RayfinAppBundle "shared\index.empty.ts") -Destination (Join-Path $SharedSrcDir "index.ts") -Force
        }

        # Registra conector fabric-semanticmodel se solicitado
        if ($ConnectSemanticModel -or -not [string]::IsNullOrWhiteSpace($SemanticModelId)) {
            $wsIdToUse = $WorkspaceId
            $itemIdToUse = $SemanticModelId
            $aliasToUse = $ConnectorName

            if ([string]::IsNullOrWhiteSpace($wsIdToUse) -or [string]::IsNullOrWhiteSpace($itemIdToUse)) {
                if ([string]::IsNullOrWhiteSpace($SemanticModelName)) {
                    throw "Informe -SemanticModelName ou os IDs explícitos (-WorkspaceId e -SemanticModelId) para conectar ao modelo semântico."
                }
                Write-Host "[..] Buscando modelo semântico '$SemanticModelName' no Fabric..." -ForegroundColor Cyan
                $searchRaw = & npx rayfin connector search $SemanticModelName --type fabric-semanticmodel --all-workspaces --json
                if ($LASTEXITCODE -ne 0) {
                    throw "Falha ao buscar modelos semânticos (execute 'npx rayfin login' se não estiver autenticado)."
                }
                # Nunca aceite resultado de outro workspace ou nomes aproximados.
                $resolveScript = Join-Path $PSScriptRoot "resolve_semantic_model.py"
                $resolveArgs = @($resolveScript, "--model-name=$SemanticModelName")
                if ($WorkspaceId) { $resolveArgs += "--workspace-id=$WorkspaceId" }
                elseif ($WorkspaceName) { $resolveArgs += "--workspace-name=$WorkspaceName" }
                if ($SemanticModelId) { $resolveArgs += "--item-id=$SemanticModelId" }
                # Arquivo UTF-8 evita perda de caracteres no pipeline do Windows PowerShell 5.1.
                $searchFile = [System.IO.Path]::GetTempFileName()
                try {
                    [System.IO.File]::WriteAllText($searchFile, ($searchRaw | Out-String), (New-Object System.Text.UTF8Encoding($false)))
                    $selectedRaw = & python @resolveArgs --input $searchFile
                    if ($LASTEXITCODE -ne 0) {
                        throw "Não foi possível resolver um único modelo semântico no workspace informado."
                    }
                } finally {
                    Remove-Item -LiteralPath $searchFile -Force
                }
                $selected = ($selectedRaw | Out-String) | ConvertFrom-Json
                $wsIdToUse = [string]$selected.workspaceId
                $itemIdToUse = [string]$selected.itemId
                if ([string]::IsNullOrWhiteSpace($aliasToUse)) {
                    $aliasToUse = [string]$selected.suggestedName
                }
            }

            if ([string]::IsNullOrWhiteSpace($aliasToUse)) {
                $aliasToUse = ($SemanticModelName.ToLowerInvariant() -replace '[^a-z0-9_]+', '_').Trim('_')
                if ([string]::IsNullOrWhiteSpace($aliasToUse)) { $aliasToUse = "semantic_model" }
            }

            Write-Host "[..] Registrando conector fabric-semanticmodel '$aliasToUse' (auth: delegated)..." -ForegroundColor Cyan
            $addRaw = & npx rayfin connector add `
                --type fabric-semanticmodel `
                --workspace-id $wsIdToUse `
                --item-id $itemIdToUse `
                --name $aliasToUse `
                --operations executeQuery `
                --yes `
                --json
            if ($LASTEXITCODE -ne 0) {
                throw "Falha ao registrar conector '$aliasToUse': $($addRaw | Out-String)"
            }
            $addJson = ($addRaw | Out-String) | ConvertFrom-Json
            if ($addJson.packages -and $addJson.packages.Count -gt 0) {
                $pkgSpecs = @($addJson.packages | ForEach-Object {
                    if ($_.version) { "$($_.name)@$($_.version)" } else { "$($_.name)" }
                })
                Write-Host "[..] Instalando pacotes do conector em @rayfin-app/frontend: $($pkgSpecs -join ', ')" -ForegroundColor Cyan
                & npm install -w "@rayfin-app/frontend" @pkgSpecs
                if ($LASTEXITCODE -ne 0) { throw "Falha ao instalar pacotes do conector." }
            }
            if ($addJson.name) { $ConnectorName = [string]$addJson.name }
        }
    } finally {
        Pop-Location
    }

    # Detecta conector efetivamente declarado no rayfin.yml
    $detectedConnector = (& python $PatchScript --file $RayfinYmlPath --detect-connector | Out-String).Trim()
    if ($LASTEXITCODE -ne 0) {
        throw "Não foi possível identificar um único conector de modelo semântico em rayfin.yml."
    }
    if ($ConnectorName -and $detectedConnector -ne $ConnectorName) {
        throw "O conector declarado em rayfin.yml não corresponde ao alias solicitado '$ConnectorName'."
    }
    if (($ConnectSemanticModel -or $SemanticModelId) -and -not $detectedConnector) {
        throw "Conector de modelo semântico solicitado, mas não encontrado em rayfin.yml."
    }
    $effectiveConnector = if ($detectedConnector) { $detectedConnector } else { $null }

    # Limpa arquivos obsoletos em src/generated antes de sincronizar
    $GenDir = Join-Path $FrontendDir "src\generated"
    if (Test-Path $GenDir) { Remove-Item -Path $GenDir -Recurse -Force }
    New-Item -ItemType Directory -Path $GenDir -Force | Out-Null

    Copy-Item (Join-Path $RayfinAppBundle "frontend\App.tsx") -Destination (Join-Path $GenDir "App.tsx") -Force
    Copy-Item (Join-Path $RayfinAppBundle "frontend\app.css") -Destination (Join-Path $GenDir "app.css") -Force
    Copy-Item (Join-Path $RayfinAppBundle "frontend\dax.ts") -Destination (Join-Path $GenDir "dax.ts") -Force
    Copy-Item (Join-Path $RayfinAppBundle "model-schema.json") -Destination (Join-Path $GenDir "model-schema.json") -Force

    $runtimeObj = [ordered]@{
        mode              = "production"
        connectorName     = $effectiveConnector
        postgresEnabled   = $PostgresEnabled
        semanticModelName = $SemanticModelName
        licenseMode       = $LicenseMode
    }
    $runtimeJson = $runtimeObj | ConvertTo-Json -Depth 4
    [System.IO.File]::WriteAllText((Join-Path $GenDir "runtime-config.json"), $runtimeJson, (New-Object System.Text.UTF8Encoding($false)))

    # Liga src/App.tsx ao componente gerado preservando EmptyStatePreview.tsx
    $appTsxContent = @"
import { GeneratedFabricApp } from './generated/App';

function App() {
  return <GeneratedFabricApp />;
}

export default App;
"@
    [System.IO.File]::WriteAllText((Join-Path $FrontendDir "src\App.tsx"), $appTsxContent, (New-Object System.Text.UTF8Encoding($false)))
    Write-Host "[OK] Bundle oficial Rayfin v2.2.0 sincronizado (conector: $(if ($effectiveConnector) { $effectiveConnector } else { 'pendente' }))." -ForegroundColor Green
} else {
    Write-Warning "Modo estático personalizado detectado ($SourceFolder/index.html sem rayfin-app/). Certifique-se de que não substitui integração real quando necessário."
    if (Test-Path $PublicDir) {
        Get-ChildItem -Path $PublicDir -Force | Where-Object { $_.Name -ne "fabric-app.svg" } | Remove-Item -Recurse -Force
    } else {
        New-Item -ItemType Directory -Path $PublicDir -Force | Out-Null
    }
    Copy-Item -Path $SourceIndex -Destination (Join-Path $FrontendDir "index.html") -Force
    $SkipItems = @("index.html", "README.md", "sql", ".gitkeep", "rayfin-app")
    Get-ChildItem -Path $SourcePath -Force | Where-Object {
        $SkipItems -notcontains $_.Name
    } | ForEach-Object {
        Copy-Item -Path $_.FullName -Destination $PublicDir -Recurse -Force
    }
    Write-Host "[OK] Frontend estático sincronizado com limpeza de arquivos obsoletos." -ForegroundColor Green
}

# 3. Atualiza rayfin/rayfin.yml de forma segura e idempotente
$patchArgs = @($PatchScript, "--file", $RayfinYmlPath)
if ($PostgresEnabled) {
    $patchArgs += "--enable-postgres"
} else {
    $patchArgs += "--disable-postgres"
}
if ($LicenseMode -eq "Power BI Pro") {
    $patchArgs += "--pro"
}
& python @patchArgs
if ($LASTEXITCODE -ne 0) {
    throw "Falha ao atualizar rayfin/rayfin.yml."
}
Write-Host "[OK] rayfin.yml atualizado (PostgreSQL: $PostgresStatus; modo: $LicenseMode)." -ForegroundColor Green

# 4. Build, typecheck e deploy
Push-Location $RayfinDir
try {
    if ($DevOnly) {
        Write-Host "[..] Iniciando ambiente local (npm run dev)..." -ForegroundColor Cyan
        & npm run dev
        if ($LASTEXITCODE -ne 0) {
            throw "Falha ao executar npm run dev (exit code: $LASTEXITCODE)."
        }
    } else {
        if ($IsOfficialRayfinBundle) {
            Write-Host "[..] Validando tipos (npm run typecheck)..." -ForegroundColor Cyan
            & npm run typecheck
            if ($LASTEXITCODE -ne 0) {
                throw "Falha no typecheck (npm run typecheck, exit code: $LASTEXITCODE)."
            }
        }

        Write-Host "[..] Gerando build de produção (npm run build:fabric)..." -ForegroundColor Cyan
        & npm run build:fabric
        if ($LASTEXITCODE -ne 0) {
            throw "Falha no build (npm run build:fabric, exit code: $LASTEXITCODE)."
        }

        Write-Host "[..] Publicando Fabric App (npx rayfin up --json)..." -ForegroundColor Cyan
        $upArgs = @("rayfin", "up", "--json")
        if (-not [string]::IsNullOrWhiteSpace($WorkspaceId)) {
            $upArgs += @("--workspace-id", $WorkspaceId)
        } elseif (-not [string]::IsNullOrWhiteSpace($WorkspaceName)) {
            $upArgs += @("--workspace", $WorkspaceName)
        }

        $upRaw = & npx @upArgs
        $upExit = $LASTEXITCODE
        $upText = ($upRaw | Out-String).Trim()
        Write-Host $upText

        $upJson = $null
        try { $upJson = $upText | ConvertFrom-Json } catch { $upJson = $null }

        if ($upExit -ne 0) {
            if ($upJson -and $upJson.status -eq "partial") {
                $blockers = ($upJson.readiness.blockers | ForEach-Object { "$($_.code): $($_.message)" }) -join "; "
                throw "Deploy parcial (readiness not-ready): $blockers"
            }
            if ($upJson -and $upJson.error) {
                throw "Falha no deploy [$($upJson.error.code)]: $($upJson.error.message) $($upJson.error.recoveryHint)"
            }
            throw "Falha no deploy (npx rayfin up --json, exit code: $upExit)."
        }

        if ($upJson -and $upJson.readiness -and $upJson.readiness.status -eq "not-ready") {
            throw "Deploy reportou readiness 'not-ready'. Verifique os conectores antes de considerar homologado."
        }
    }
} finally {
    Pop-Location
}

if (-not $DevOnly) {
    Write-Host ""
    Write-Host "==================================================================" -ForegroundColor Cyan
    Write-Host " DEPLOY CONCLUÍDO — PRÓXIMOS PASSOS NO POWER BI" -ForegroundColor Cyan
    Write-Host "==================================================================" -ForegroundColor Cyan
    Write-Host "  1. Abra o workspace '$WorkspaceName' em https://app.powerbi.com"
    Write-Host "  2. Clique no item '$RayfinAppName' (tipo Aplicativo)"
    if ($PostgresEnabled) {
        Write-Host "  3. Em 'Banco de dados', confirme o PostgreSQL associado (entidade FabricAppAction criada no deploy)."
    } else {
        Write-Host "  3. Aplicativo publicado em modo somente leitura analítica (sem PostgreSQL)."
    }
    Write-Host "  4. Valide os itens em: $(Join-Path $ProjectDir 'standards\deploy-checklist.md')"
    Write-Host "==================================================================" -ForegroundColor Cyan
}
