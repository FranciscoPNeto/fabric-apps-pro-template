# Padrões Técnicos — Fabric Apps (Power BI Pro)

Estas regras valem para todos os Fabric Apps construídos a partir de `_template-pro/` com foco em **workspaces Power BI Pro** e arquitetura oficial **Rayfin v2.2.0**.

## 1. SDK e arquitetura base
- Utilizar o **Rayfin SDK v2.2.0** (`@microsoft/create-rayfin@2.2.0`, `@microsoft/rayfin-cli`, packs `connectors`, `analytics` e opcionalmente `data-modeling`).
- Manter configurações locais (`rayfin/.env`, `rayfin/.temp/`, `rayfin/.project.json`, `rayfin/.lockfile.json`, `rayfin/.deployments.json`, `rayfin/connectors/*/metadata.json`, pasta `deploy/`) ignoradas pelo Git.
- Exigir **Node.js >= 22.19.0** para build e deploy com Rayfin.

## 2. Integração com o modelo semântico Power BI
- Conectar exclusivamente via conector oficial **`fabric-semanticmodel`** com operação **`executeQuery`** e **`auth.type: delegated`** (o runtime rejeita `application`).
- **Nunca duplicar cálculos DAX no frontend.** Sempre referenciar diretamente as medidas visíveis de `MODEL_METADATA.md`.
- **Nunca usar fallback silencioso para dados simulados em produção.** Se o conector não estiver configurado ou retornar erro (ex.: `401 GroupNotAccessible`), exibir estado informativo claro em `pt-BR`.
- **Privacidade do frontend:** não embutir `previewRows`, objetos ocultos, expressões DAX brutas nem IDs de workspace/item no `model-schema.json` de produção.

## 3. Persistência de dados (PostgreSQL opcional)
- Apps exclusivamente analíticos operam com `services.data.enabled: false` (padrão).
- Quando persistência transacional for necessária, habilitar com `-EnablePostgres` usando entidades decoradas em `packages/data/src/` com `@authenticated('*')` e `@text({ max: N })` explícito.
- **Nunca** usar `localStorage` como substituto de banco transacional em produção.

## 4. Compatibilidade obrigatória com Power BI Pro
```yaml
services:
  data:
    enabled: false          # ou enabled: true + dialect: postgresql
  storage:
    enabled: false
  functions:
    enabled: false
  staticHosting:
    assetAccess: protected  # ou embedded.only: true
```
- **NÃO** utilizar Rayfin Functions (`services.functions.enabled: false`).
- **NÃO** utilizar File Storage (`services.storage.enabled: false`).
- **NÃO** habilitar acesso anônimo (`@anonymous()` / `anonymousAccess: true`).
- **NÃO** depender de capacidades F/P ou Fabric Trial.

## 5. Scripts e ambiente Windows
- Todos os scripts PowerShell (`.ps1`) devem ser salvos em **UTF-8 com BOM** para compatibilidade com Windows PowerShell 5.1.
- Executar `.\tests\run-tests.ps1` após alterações no template.

## 6. Segurança e higiene do repositório
- Não commitar credenciais, segredos, modelos de clientes (`.pbip`, `.pbit`, `.pbix`, `.abf`), dados simulados/agregados de clientes ou IDs de workspace/item.
