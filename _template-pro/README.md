# {{APP_NAME}} — Fabric App (Power BI Pro)

Projeto criado a partir de `_template-pro/` para publicar **Fabric Apps** compatíveis com **Power BI Pro** usando a arquitetura oficial **Rayfin v2.2.0**.

## Configuração do projeto

- **App:** `{{APP_NAME}}`
- **Workspace Power BI:** `{{WORKSPACE_NAME}}`
- **Modelo Semântico:** `{{SEMANTIC_MODEL_NAME}}`
- **Modo de Licença:** `{{LICENSE_MODE}}`

## Passo a passo

### 1. Adicionar o modelo do Power BI *(automático se você usou `-ModelPath`)*
- Coloque o arquivo `.pbit` ou as pastas do projeto `.pbip` (`*.pbip`, `*.SemanticModel`, `*.Report`) dentro de `model/`.
- Se você tiver apenas um `.pbix`, exporte como `.pbit` ou `.pbip` no Power BI Desktop.

### 2. Extrair metadados *(automático se você usou `-ModelPath`)*
```powershell
python .\scripts\extract_metadata.py
```
Gera `MODEL_METADATA.md` e `model-metadata.json`.

### 3. Gerar a interface

#### Caminho A — 100% via Terminal (Padrão)
```powershell
.\scripts\generate-generic-app.ps1 -Open
```
Gera:
- `app/index.html` — **Modo Preview** (dados simulados claramente identificados para validação visual local).
- `app/rayfin-app/` — **Modo Produção** (React + Rayfin v2.2.0 com conector `fabric-semanticmodel`, sem dados simulados e sem expressões DAX brutas).

#### Caminho B — Com Agente de IA (Personalizado)
1. Edite [PROMPT.md](PROMPT.md) com o objetivo de negócio e as telas desejadas.
2. Peça ao seu agente de IA para ler `PROMPT.md`, `MODEL_METADATA.md` e `standards/` e construir a interface em `app-personalizado/` (preservando `app/`).

### 4. Publicar no Power BI Pro (via terminal)
```powershell
# Somente leitura analítica (sem PostgreSQL — padrão)
.\scripts\deploy-fabric-app.ps1 -ConnectSemanticModel

# Com Gestão de Ações em PostgreSQL
.\scripts\deploy-fabric-app.ps1 -ConnectSemanticModel -EnablePostgres

# Republicar desabilitando PostgreSQL em projeto reutilizado
.\scripts\deploy-fabric-app.ps1 -SkipPostgres

# Publicar versão personalizada
.\scripts\deploy-fabric-app.ps1 -SourceFolder "app-personalizado" -ConnectSemanticModel

# Simulação sem alterar arquivos ou nuvem
.\scripts\deploy-fabric-app.ps1 -DryRun -ConnectSemanticModel
```

### 5. Validar no Power BI
Siga [standards/deploy-checklist.md](standards/deploy-checklist.md).
