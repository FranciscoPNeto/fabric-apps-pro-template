<#
.SYNOPSIS
    Cria um novo projeto de Fabric App (Power BI Pro) em apps/<Name> a partir da pasta _template-pro/.

.EXAMPLE
    .\scripts\new-fabric-app-pro.ps1 -Name "estoque-alerta"

.EXAMPLE
    .\scripts\new-fabric-app-pro.ps1 -Name "meu-app" -WorkspaceName "Meu-Workspace" -ModelPath "C:\caminho\meu-relatorio.pbip"

.EXAMPLE
    .\scripts\new-fabric-app-pro.ps1 -Name "meu-app" -WorkspaceName "Meu-Workspace" -ModelPath "C:\caminho\meu-relatorio.pbip" -GenerateGeneric -Open
#>

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[a-zA-Z0-9][a-zA-Z0-9_-]*$')]
    [string]$Name,

    [string]$WorkspaceName = "",

    [string]$SemanticModelName = "",

    [ValidateSet("Power BI Pro", "Fabric Capacity")]
    [string]$LicenseMode = "Power BI Pro",

    [string]$ModelPath = "",

    [switch]$GenerateGeneric,

    [switch]$Open,

    [switch]$Force
)

$ErrorActionPreference = "Stop"

# Valida o caminho do modelo antecipadamente (se informado) e impede seleção ambígua silenciosa
$ResolvedModel = $null
$SelectedKind = ""
$SelectedPrimary = ""
$SelectedReport = ""

if (-not [string]::IsNullOrWhiteSpace($ModelPath)) {
    $ResolvedModel = Resolve-Path $ModelPath
    $mp = $ResolvedModel.Path

    if (Test-Path $mp -PathType Leaf) {
        $ext = [System.IO.Path]::GetExtension($mp).ToLowerInvariant()
        if ($ext -eq ".pbix") {
            throw "O arquivo '$mp' é um .pbix (modelo binário). Exporte como .pbit ou .pbip no Power BI Desktop antes de continuar."
        } elseif ($ext -eq ".pbip") {
            $parentDir = Split-Path -Parent $mp
            $pbipBase = [System.IO.Path]::GetFileNameWithoutExtension($mp)
            $exactSm = Join-Path $parentDir "$pbipBase.SemanticModel"
            $exactRp = Join-Path $parentDir "$pbipBase.Report"

            if (Test-Path $exactSm -PathType Container) {
                $SelectedKind = "pbip"
                $SelectedPrimary = $exactSm
                if (Test-Path $exactRp -PathType Container) { $SelectedReport = $exactRp }
            } else {
                $smDirs = @(Get-ChildItem -Path $parentDir -Directory -Filter "*.SemanticModel")
                if ($smDirs.Count -eq 1) {
                    $SelectedKind = "pbip"
                    $SelectedPrimary = $smDirs[0].FullName
                    if (Test-Path $exactRp -PathType Container) { $SelectedReport = $exactRp }
                } elseif ($smDirs.Count -gt 1) {
                    $lista = ($smDirs | ForEach-Object { $_.Name }) -join ", "
                    throw "Múltiplas pastas .SemanticModel encontradas ao lado de '$mp' e nenhuma corresponde a '$pbipBase.SemanticModel': $lista. Informe diretamente a pasta .SemanticModel desejada em -ModelPath."
                } else {
                    throw "Pasta '$pbipBase.SemanticModel' não encontrada ao lado de '$mp'."
                }
            }
        } elseif ($ext -eq ".pbit") {
            $SelectedKind = "pbit"
            $SelectedPrimary = $mp
        } else {
            throw "Extensão não suportada: '$ext'. Use .pbip, .pbit ou uma pasta .SemanticModel."
        }
    } else {
        if ($mp.EndsWith(".SemanticModel", [System.StringComparison]::OrdinalIgnoreCase)) {
            $SelectedKind = "sm"
            $SelectedPrimary = $mp
            $stem = (Split-Path -Leaf $mp) -replace '\.SemanticModel$', ''
            $exactRp = Join-Path (Split-Path -Parent $mp) "$stem.Report"
            if (Test-Path $exactRp -PathType Container) { $SelectedReport = $exactRp }
        } else {
            $smDirs = @(Get-ChildItem -Path $mp -Directory -Filter "*.SemanticModel")
            $pbips = @(Get-ChildItem -Path $mp -File -Filter "*.pbip")
            $pbits = @(Get-ChildItem -Path $mp -File -Filter "*.pbit")

            if ($smDirs.Count -gt 1) {
                $lista = ($smDirs | ForEach-Object { $_.Name }) -join ", "
                throw "Múltiplos modelos .SemanticModel encontrados em '$mp': $lista. Informe o caminho exato do .pbip ou da pasta .SemanticModel em -ModelPath."
            }
            if ($pbips.Count -gt 1) {
                $lista = ($pbips | ForEach-Object { $_.Name }) -join ", "
                throw "Múltiplos arquivos .pbip encontrados em '$mp': $lista. Informe o arquivo .pbip exato em -ModelPath."
            }
            if ($pbits.Count -gt 1) {
                $lista = ($pbits | ForEach-Object { $_.Name }) -join ", "
                throw "Múltiplos arquivos .pbit encontrados em '$mp': $lista. Informe o arquivo .pbit exato em -ModelPath."
            }
            if ($smDirs.Count -eq 1 -and $pbits.Count -eq 1) {
                throw "Modelo ambíguo em '$mp': encontrados '$($smDirs[0].Name)' e '$($pbits[0].Name)'. Informe o caminho exato em -ModelPath."
            }

            if ($smDirs.Count -eq 1) {
                $SelectedKind = "sm"
                $SelectedPrimary = $smDirs[0].FullName
                $stem = $smDirs[0].Name -replace '\.SemanticModel$', ''
                $exactRp = Join-Path $mp "$stem.Report"
                if (Test-Path $exactRp -PathType Container) { $SelectedReport = $exactRp }
            } elseif ($pbits.Count -eq 1) {
                $SelectedKind = "pbit"
                $SelectedPrimary = $pbits[0].FullName
            } else {
                $pbixs = @(Get-ChildItem -Path $mp -File -Filter "*.pbix")
                if ($pbixs.Count -gt 0) {
                    throw "Encontrado apenas arquivo .pbix ('$($pbixs[0].Name)'). Exporte como .pbit ou .pbip no Power BI Desktop antes de continuar."
                }
                throw "Nenhum modelo .pbip, .SemanticModel ou .pbit encontrado em '$mp'."
            }
        }
    }
}

# Pergunta o nome real do workspace no Power BI se não foi informado por parâmetro
while ([string]::IsNullOrWhiteSpace($WorkspaceName)) {
    $WorkspaceName = (Read-Host "Informe o nome exato do Workspace no Power BI").Trim()
    if ([string]::IsNullOrWhiteSpace($WorkspaceName)) {
        Write-Warning "O nome do workspace no Power BI é obrigatório."
    }
}

# Detecta automaticamente o nome do modelo semântico se não foi informado
if ([string]::IsNullOrWhiteSpace($SemanticModelName)) {
    if ($SelectedPrimary) {
        if ($SelectedKind -eq "pbit") {
            $SemanticModelName = [System.IO.Path]::GetFileNameWithoutExtension($SelectedPrimary)
        } else {
            $SemanticModelName = (Split-Path -Leaf $SelectedPrimary) -replace '\.SemanticModel$', ''
        }
    } else {
        $SemanticModelName = $Name
    }
}

$RootDir = Split-Path -Parent $PSScriptRoot
$TemplateDir = Join-Path $RootDir "_template-pro"
$AppsDir = Join-Path $RootDir "apps"
$TargetDir = Join-Path $AppsDir $Name

if (-not (Test-Path $TemplateDir)) {
    throw "Pasta de template não encontrada em: $TemplateDir"
}

if (Test-Path $TargetDir) {
    if ($Force) {
        Remove-Item -Path $TargetDir -Recurse -Force
    } else {
        throw "O diretório '$TargetDir' já existe. Use -Force para sobrescrever ou escolha outro nome."
    }
}

New-Item -ItemType Directory -Path $AppsDir -Force | Out-Null
Copy-Item -Path $TemplateDir -Destination $TargetDir -Recurse -Force

# Remove qualquer cache Python eventualmente copiado do template
Get-ChildItem -Path $TargetDir -Directory -Recurse -Filter "__pycache__" -ErrorAction SilentlyContinue |
    Remove-Item -Recurse -Force

# Substitui placeholders nos arquivos de documentação/prompt
$PlaceholderFiles = @(
    (Join-Path $TargetDir "README.md"),
    (Join-Path $TargetDir "PROMPT.md")
)

foreach ($file in $PlaceholderFiles) {
    if (Test-Path $file) {
        $content = Get-Content -Path $file -Raw -Encoding UTF8
        $content = $content.Replace("{{APP_NAME}}", $Name)
        $content = $content.Replace("{{WORKSPACE_NAME}}", $WorkspaceName)
        $content = $content.Replace("{{SEMANTIC_MODEL_NAME}}", $SemanticModelName)
        $content = $content.Replace("{{LICENSE_MODE}}", $LicenseMode)
        [System.IO.File]::WriteAllText($file, $content, (New-Object System.Text.UTF8Encoding($false)))
    }
}

# Salva app-config.json com os metadados do projeto para scripts e automações
$AppConfig = [ordered]@{
    appName           = $Name
    workspaceName     = $WorkspaceName
    semanticModelName = $SemanticModelName
    licenseMode       = $LicenseMode
    createdAt         = (Get-Date).ToString("o")
}
$AppConfigPath = Join-Path $TargetDir "app-config.json"
$AppConfigJson = $AppConfig | ConvertTo-Json -Depth 4
[System.IO.File]::WriteAllText($AppConfigPath, $AppConfigJson, (New-Object System.Text.UTF8Encoding($false)))

Write-Host "[OK] Novo Fabric App (Power BI Pro) criado em: $TargetDir" -ForegroundColor Green
Write-Host "     Workspace Power BI : $WorkspaceName" -ForegroundColor DarkGray
Write-Host "     Modelo Semântico   : $SemanticModelName" -ForegroundColor DarkGray
Write-Host "     Modo de Licença    : $LicenseMode" -ForegroundColor DarkGray

# Copia modelo (.pbit ou .SemanticModel/.Report) sem arquivos de cache local
if ($SelectedPrimary) {
    $ModelDest = Join-Path $TargetDir "model"

    if ($SelectedKind -eq "pbit") {
        Copy-Item -Path $SelectedPrimary -Destination $ModelDest -Force
    } else {
        if ((Test-Path $ResolvedModel.Path -PathType Leaf) -and ([System.IO.Path]::GetExtension($ResolvedModel.Path).ToLowerInvariant() -eq ".pbip")) {
            Copy-Item -Path $ResolvedModel.Path -Destination $ModelDest -Force
        }
        Copy-Item -Path $SelectedPrimary -Destination $ModelDest -Recurse -Force
        if ($SelectedReport -and (Test-Path $SelectedReport -PathType Container)) {
            Copy-Item -Path $SelectedReport -Destination $ModelDest -Recurse -Force
        }

        # Higienização: remove cache.abf e localSettings.json copiados do Power BI Desktop
        Get-ChildItem -Path $ModelDest -Recurse -File -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -eq "cache.abf" -or $_.Name -eq "localSettings.json" } |
            Remove-Item -Force
    }

    Write-Host "[OK] Modelo copiado para: $ModelDest" -ForegroundColor Green

    $Extractor = Join-Path $TargetDir "scripts\extract_metadata.py"
    if (Get-Command python -ErrorAction SilentlyContinue) {
        Write-Host "[..] Extraindo metadados do modelo..." -ForegroundColor Cyan
        & python $Extractor
        if ($LASTEXITCODE -ne 0) {
            throw "Falha ao extrair metadados do modelo (exit code: $LASTEXITCODE). Verifique se o arquivo é um .pbip ou .pbit válido."
        }
    } else {
        Write-Warning "Python não encontrado no PATH. Execute manualmente: python `"$Extractor`""
    }
}

# Opcionalmente gera o aplicativo genérico imediatamente
if ($GenerateGeneric) {
    $GenericScript = Join-Path $TargetDir "scripts\generate-generic-app.ps1"
    if (Test-Path $GenericScript) {
        Write-Host "[..] Gerando aplicativo padrão automaticamente (-GenerateGeneric)..." -ForegroundColor Cyan
        $genParams = @{ Force = $true }
        if ($Open) { $genParams["Open"] = $true }
        & $GenericScript @genParams
    }
}

Write-Host ""
Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host " RESUMO DO PROJETO GERADO" -ForegroundColor Cyan
Write-Host "==================================================================" -ForegroundColor Cyan
Write-Host "  Pasta do App       : $TargetDir"
Write-Host "  Workspace Power BI : $WorkspaceName"
Write-Host "  Modelo Semântico   : $SemanticModelName"
Write-Host "  Modo de Licença    : $LicenseMode"
Write-Host "  Configuração       : $AppConfigPath"
Write-Host "  Guia do projeto    : $(Join-Path $TargetDir 'README.md')"

if (-not $SelectedPrimary) {
    Write-Host ""
    Write-Host "Antes de escolher um dos caminhos abaixo:" -ForegroundColor Yellow
    Write-Host "  1. Coloque o .pbit ou projeto .pbip em: $TargetDir\model\"
    Write-Host "  2. Execute: python .\apps\$Name\scripts\extract_metadata.py"
}

Write-Host ""
Write-Host "Escolha como deseja continuar (a partir da raiz deste repositório):" -ForegroundColor Yellow
Write-Host ""
Write-Host "  CAMINHO 1 — Com Agente de IA (Personalizado / IDE ou API)" -ForegroundColor Green
Write-Host "    Abra esta pasta no seu agente de IA (ex.: Antigravity, Cursor, Copilot, Claude Code, Codex)"
Write-Host "    e envie o prompt:"
Write-Host "      `"Leia AGENTS.md, apps/$Name/PROMPT.md, apps/$Name/MODEL_METADATA.md e apps/$Name/standards/ e crie o app em apps/$Name/app-personalizado/.`"" -ForegroundColor White
Write-Host "    Depois, para publicar no Power BI Pro via terminal:" -ForegroundColor DarkGray
Write-Host "      .\apps\$Name\scripts\deploy-fabric-app.ps1 -SourceFolder `"app-personalizado`" -ConnectSemanticModel" -ForegroundColor White
Write-Host ""
Write-Host "  CAMINHO 2 — 100% via Terminal (Automático / sem agente)" -ForegroundColor Green
Write-Host "    1. Gerar preview local + pacote Rayfin de produção em apps\$Name\app\:"
Write-Host "       .\apps\$Name\scripts\generate-generic-app.ps1 -Open" -ForegroundColor White
Write-Host "    2. Publicar somente leitura analítica (Power BI Pro, sem PostgreSQL):"
Write-Host "       .\apps\$Name\scripts\deploy-fabric-app.ps1 -ConnectSemanticModel" -ForegroundColor White
Write-Host "    3. Ou publicar com gestão de ações em PostgreSQL:"
Write-Host "       .\apps\$Name\scripts\deploy-fabric-app.ps1 -ConnectSemanticModel -EnablePostgres" -ForegroundColor White
Write-Host "==================================================================" -ForegroundColor Cyan
