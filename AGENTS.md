# AGENTS.md — Instruções para Agentes de IA

Este repositório é um **template reutilizável** para criar e publicar **Fabric Apps** compatíveis com **Power BI Pro** (sem capacidade Fabric dedicada).

## Estrutura do repositório

- `_template-pro/` — base copiável para cada novo app (`PROMPT.md`, `standards/`, `scripts/`, `model/`, `app/`).
- `scripts/new-fabric-app-pro.ps1` — cria um novo app em `apps/<nome>`, copia o modelo (`.pbip`/`.pbit`) e extrai `MODEL_METADATA.md` + `model-metadata.json`.
- `apps/` — apps gerados localmente (ignorados pelo Git, exceto `.gitkeep`).

## Fluxos suportados

1. **Caminho 1 — Com Agente de IA (IDE ou API):**
   - Criar o projeto base com `.\scripts\new-fabric-app-pro.ps1` (se ainda não existir em `apps/<nome>`).
   - Ler `apps/<nome>/PROMPT.md`, `apps/<nome>/MODEL_METADATA.md` e todos os arquivos em `apps/<nome>/standards/`.
   - Construir a interface personalizada em **`apps/<nome>/app-personalizado/`** (preferencial para preservar o app genérico em `app/`) ou em `apps/<nome>/app/` quando solicitado pelo usuário.
   - Publicar via `.\apps\<nome>\scripts\deploy-fabric-app.ps1 -SourceFolder "app-personalizado"` (ou orientar o usuário a executá-lo).

2. **Caminho 2 — 100% via Terminal (sem agente):**
   - `.\scripts\new-fabric-app-pro.ps1 -Name "<nome>" -WorkspaceName "<workspace>" -ModelPath "<caminho.pbip|.pbit>" -GenerateGeneric -Open`
   - `.\apps\<nome>\scripts\deploy-fabric-app.ps1`

## Regras obrigatórias (Power BI Pro)

- Usar **autenticação delegada** para consultar o modelo semântico Power BI.
- **Nunca duplicar cálculos DAX no frontend** — sempre referenciar medidas/colunas reais de `MODEL_METADATA.md`.
- Ao habilitar banco de dados no `rayfin/rayfin.yml` para workspaces Power BI Pro, **sempre** definir:
  ```yaml
  services:
    data:
      enabled: true
      dialect: postgresql
    storage:
      enabled: false
    functions:
      enabled: false
  ```
- **Não** usar Rayfin Functions, File Storage ou acesso anônimo.
- O PostgreSQL integrado fica **dentro** do item **Aplicativo** no Power BI (menu **Banco de dados**), não como item solto no workspace.

## Convenções técnicas e segurança

- **Scripts PowerShell (`.ps1`):** sempre salvar em **UTF-8 com BOM** (compatibilidade com Windows PowerShell 5.1).
- **Higiene do repositório template:** **nunca** commitar neste repositório:
  - Conteúdo de `apps/<nome>/` ou `deploy/`
  - Modelos de clientes (`.pbip`, `.pbit`, `.pbix`, `.SemanticModel/`, `.Report/`, `*.abf`)
  - Segredos ou estado local (`.env`, `.env.local`, `**/rayfin/.env`, `**/rayfin/.project.json`, `**/rayfin/.lockfile.json`)
  - URLs reais de apps, IDs de workspaces ou dados agregados de clientes.
- Textos visíveis ao usuário devem estar em **português do Brasil (`pt-BR`)**.
