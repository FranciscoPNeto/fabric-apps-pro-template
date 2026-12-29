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

# Valida o caminho do modelo antecipadamente (se informado)
$ResolvedModel = $null
if (-not [string]::IsNullOrWhiteSpace($ModelPath)) {
    $ResolvedModel = Resolve-Path $ModelPath
}

# Pergunta o nome real do workspace no Power BI se não foi informado por parâmetro
while ([string]::IsNullOrWhiteSpace($WorkspaceName)) {
    $WorkspaceName = (Read-Host "Informe o nome exato do Workspace no Power BI").Trim()
    if ([string]::IsNullOrWhiteSpace($WorkspaceName)) {
        Write-Warning "O nome do workspace no Power BI é obrigatório."
    }
}

# Detecta automaticamente o nome do modelo semântico pelo .pbip/.pbit/.SemanticModel se não foi informado
if ([string]::IsNullOrWhiteSpace($SemanticModelName)) {
    if ($null -ne $ResolvedModel) {
        if (Test-Path $ResolvedModel.Path -PathType Leaf) {
            $ext = [System.IO.Path]::GetExtension($ResolvedModel.Path).ToLowerInvariant()
            if ($ext -eq ".pbip") {
                $parentDir = Split-Path -Parent $ResolvedModel.Path
                $pbipBase = [System.IO.Path]::GetFileNameWithoutExtension($ResolvedModel.Path)
                $exactSmDir = Join-Path $parentDir "$pbipBase.SemanticModel"
                if (Test-Path $exactSmDir -PathType Container) {
                    $SemanticModelName = $pbipBase
                } else {
                    $smDir = Get-ChildItem -Path $parentDir -Directory -Filter "*.SemanticModel" | Select-Object -First 1
                    if ($smDir) {
                        $SemanticModelName = $smDir.Name -replace '\.SemanticModel$', ''
                    } else {
                        $SemanticModelName = $pbipBase
                    }
                }
            } else {
                $SemanticModelName = [System.IO.Path]::GetFileNameWithoutExtension($ResolvedModel.Path)
            }
        } else {
            $smDir = Get-ChildItem -Path $ResolvedModel.Path -Directory -Filter "*.SemanticModel" | Select-Object -First 1
            $pbipFile = Get-ChildItem -Path $ResolvedModel.Path -File -Filter "*.pbip" | Select-Object -First 1
            $pbitFile = Get-ChildItem -Path $ResolvedModel.Path -File -Filter "*.pbit" | Select-Object -First 1

            if ($smDir) {
                $SemanticModelName = $smDir.Name -replace '\.SemanticModel$', ''
            } elseif ($pbipFile) {
                $SemanticModelName = $pbipFile.BaseName
            } elseif ($pbitFile) {
                $SemanticModelName = $pbitFile.BaseName
            } else {
                $SemanticModelName = $Name
            }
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

# Copia modelo (.pbit ou .pbip/.SemanticModel) se informado
if ($null -ne $ResolvedModel) {
    $ModelDest = Join-Path $TargetDir "model"

    if (Test-Path $ResolvedModel.Path -PathType Leaf) {
        $ext = [System.IO.Path]::GetExtension($ResolvedModel.Path).ToLowerInvariant()
        if ($ext -eq ".pbip") {
            $parentDir = Split-Path -Parent $ResolvedModel.Path
            $pbipBase = [System.IO.Path]::GetFileNameWithoutExtension($ResolvedModel.Path)
            Copy-Item -Path $ResolvedModel.Path -Destination $ModelDest -Force

            $exactSm = Join-Path $parentDir "$pbipBase.SemanticModel"
            $exactRp = Join-Path $parentDir "$pbipBase.Report"
            if (Test-Path $exactSm -PathType Container) {
                Copy-Item -Path $exactSm -Destination $ModelDest -Recurse -Force
                if (Test-Path $exactRp -PathType Container) {
                    Copy-Item -Path $exactRp -Destination $ModelDest -Recurse -Force
                }
            } else {
                Get-ChildItem -Path $parentDir -Directory | Where-Object {
                    $_.Name -like "*.SemanticModel" -or $_.Name -like "*.Report"
                } | ForEach-Object {
                    Copy-Item -Path $_.FullName -Destination $ModelDest -Recurse -Force
                }
            }
        } else {
            Copy-Item -Path $ResolvedModel.Path -Destination $ModelDest -Force
        }
    } else {
        $smDirs = Get-ChildItem -Path $ResolvedModel.Path -Directory | Where-Object {
            $_.Name -like "*.SemanticModel" -or $_.Name -like "*.Report"
        }
        $pbips = Get-ChildItem -Path $ResolvedModel.Path -File -Filter "*.pbip"
        $pbits = Get-ChildItem -Path $ResolvedModel.Path -File -Filter "*.pbit"

        if ($smDirs.Count -gt 0 -or $pbips.Count -gt 0) {
            foreach ($f in $pbips) { Copy-Item -Path $f.FullName -Destination $ModelDest -Force }
            foreach ($d in $smDirs) { Copy-Item -Path $d.FullName -Destination $ModelDest -Recurse -Force }
        } elseif ($pbits.Count -gt 0) {
            foreach ($f in $pbits) { Copy-Item -Path $f.FullName -Destination $ModelDest -Force }
        } else {
            Copy-Item -Path (Join-Path $ResolvedModel.Path "*") -Destination $ModelDest -Recurse -Force
        }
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

if ($null -eq $ResolvedModel) {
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
Write-Host "      .\apps\$Name\scripts\deploy-fabric-app.ps1 -SourceFolder `"app-personalizado`"" -ForegroundColor White
Write-Host ""
Write-Host "  CAMINHO 2 — 100% via Terminal (Automático / sem agente)" -ForegroundColor Green
Write-Host "    1. Gerar e abrir o app padrão (genérico) em apps\$Name\app\:"
Write-Host "       .\apps\$Name\scripts\generate-generic-app.ps1 -Open" -ForegroundColor White
Write-Host "    2. Publicar no Power BI Pro (Rayfin + PostgreSQL):"
Write-Host "       .\apps\$Name\scripts\deploy-fabric-app.ps1" -ForegroundColor White
Write-Host "==================================================================" -ForegroundColor Cyan
