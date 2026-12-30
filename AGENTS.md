# AGENTS.md — Instruções para Agentes de IA

Este repositório é um **template reutilizável** para criar e publicar **Fabric Apps** compatíveis com **Power BI Pro** (sem capacidade Fabric dedicada), utilizando a arquitetura oficial **Rayfin v2.2.0**.

## Estrutura do repositório

- `_template-pro/` — base copiável para cada novo app (`PROMPT.md`, `standards/`, `scripts/`, `model/`, `app/`).
- `scripts/new-fabric-app-pro.ps1` — cria um novo app em `apps/<nome>`, valida unicidade do modelo (`.pbip`/`.pbit`/`.SemanticModel`), remove caches locais (`cache.abf`, `localSettings.json`) e extrai `MODEL_METADATA.md` + `model-metadata.json`.
- `tests/` — suíte automatizada (`run-tests.ps1`, `test_extract_metadata.py`, `test_generate_generic_app.py`).
- `apps/` — apps gerados localmente (ignorados pelo Git, exceto `.gitkeep`).

## Fluxos suportados

1. **Caminho 1 — Com Agente de IA (IDE ou API):**
   - Criar o projeto base com `.\scripts\new-fabric-app-pro.ps1` (se ainda não existir em `apps/<nome>`).
   - Ler `apps/<nome>/PROMPT.md`, `apps/<nome>/MODEL_METADATA.md` e todos os arquivos em `apps/<nome>/standards/`.
   - Construir a interface personalizada em **`apps/<nome>/app-personalizado/`** (preferencial para preservar o app padrão em `app/`).
   - Para produção com dados reais do modelo semântico, usar o conector oficial `fabric-semanticmodel` (`auth.type: delegated`, operação `executeQuery`) via `RayfinClient` + `useSemanticModelQuery` / `querySemanticModel`.
   - Publicar via `.\apps\<nome>\scripts\deploy-fabric-app.ps1 -SourceFolder "app-personalizado" -ConnectSemanticModel` (adicione `-EnablePostgres` se houver persistência transacional).

2. **Caminho 2 — 100% via Terminal (sem agente):**
   - `.\scripts\new-fabric-app-pro.ps1 -Name "<nome>" -WorkspaceName "<workspace>" -ModelPath "<caminho.pbip|.pbit>" -GenerateGeneric -Open`
   - Somente leitura analítica (sem PostgreSQL): `.\apps\<nome>\scripts\deploy-fabric-app.ps1 -ConnectSemanticModel`
   - Com gestão de ações em PostgreSQL: `.\apps\<nome>\scripts\deploy-fabric-app.ps1 -ConnectSemanticModel -EnablePostgres`

## Separação obrigatória: Preview vs. Produção

- **Preview (`app/index.html`):** apenas visualização local com dados simulados claramente identificados.
- **Produção (`app/rayfin-app/`):** dados exclusivamente reais via conector `fabric-semanticmodel` com autenticação delegada. **Nunca** substituir dados reais por valores simulados em caso de erro ou conexão pendente — exibir estado informativo de conexão pendente/erro.
- O arquivo `app/rayfin-app/model-schema.json` **não** contém `previewRows`, objetos ocultos, expressões DAX brutas nem IDs de workspace/item.

## Regras obrigatórias (Power BI Pro)

- **Conector `fabric-semanticmodel`:** sempre `auth.type: delegated` e operação `executeQuery` (respeita RLS e permissões do usuário logado).
- **Nunca duplicar cálculos DAX no frontend** — referenciar diretamente as medidas visíveis de `MODEL_METADATA.md`.
- **PostgreSQL opcional:** desabilitado por padrão (`services.data.enabled: false`). Quando habilitado (`-EnablePostgres`), definir explicitamente no `rayfin/rayfin.yml`:
  ```yaml
  services:
    data:
      enabled: true
      dialect: postgresql
    storage:
      enabled: false
    functions:
      enabled: false
    staticHosting:
      assetAccess: protected
  ```
- **Não** usar Rayfin Functions, File Storage ou acesso anônimo (`@anonymous()`).
- **Não** usar `localStorage` como substituto de persistência transacional em produção.
- O PostgreSQL integrado fica **dentro** do item **Aplicativo** no Power BI (menu **Banco de dados**), não como item solto no workspace.

## Convenções técnicas e segurança

- **Scripts PowerShell (`.ps1`):** sempre salvar em **UTF-8 com BOM** (compatibilidade com Windows PowerShell 5.1).
- **Testes:** antes de abrir PR, rodar `.\tests\run-tests.ps1`.
- **Higiene do repositório template:** **nunca** commitar `apps/<nome>/`, `deploy/`, `report-*/`, `.pbip`, `.pbit`, `.pbix`, `.SemanticModel/`, `.Report/`, `*.abf`, `.env`, `**/rayfin/.env`, `**/rayfin/.project.json`, `**/rayfin/.lockfile.json`, `**/rayfin/.deployments.json`, `**/rayfin/connectors/*/metadata.json`, URLs reais de apps ou IDs de workspaces/itens.
- Textos visíveis ao usuário devem estar em **português do Brasil (`pt-BR`)**.
