# {{APP_NAME}} — Briefing do Fabric App (Power BI Pro)

## Contexto do projeto

- **Nome do app:** `{{APP_NAME}}`
- **Workspace Power BI Pro:** `{{WORKSPACE_NAME}}`
- **Modelo semântico:** `{{SEMANTIC_MODEL_NAME}}`
- **Modo de licença:** `{{LICENSE_MODE}}` *(compatível com Power BI Pro, sem capacidade Fabric dedicada ou trial)*

> **Antes de implementar:** leia integralmente:
> 1. `MODEL_METADATA.md` (tabelas, colunas, medidas DAX e relacionamentos extraídos do modelo semântico)
> 2. `standards/fabric-app-rules.md`
> 3. `standards/design-system.md`
> 4. `standards/deploy-checklist.md`

## Pasta de saída

- Para preservar o aplicativo padrão em `app/`, construa a versão personalizada em **`app-personalizado/`**.
- Em produção, utilize a arquitetura oficial **Rayfin v2.2.0** (conector `fabric-semanticmodel` com `auth.type: delegated` e operação `executeQuery`).
- **Nunca** substitua dados reais por valores simulados caso a conexão falhe ou esteja pendente.

## Objetivo de negócio

Permitir que usuários de negócio analisem os indicadores reais do modelo semântico `{{SEMANTIC_MODEL_NAME}}` e, opcionalmente, registrem/acompanhem ações diretamente no mesmo aplicativo com PostgreSQL integrado.

## Requisitos funcionais

### Tela 1 — Visão analítica (leitura real do modelo semântico)
- Exibir os principais KPIs diretamente das medidas DAX documentadas em `MODEL_METADATA.md` (sem duplicar DAX no frontend).
- Tratar explicitamente estados de carregamento, conexão pendente, erro de consulta e falta de permissão/RLS.
- Exibir tabela/lista para seleção de item ou entidade de negócio.

### Tela 2 — Gestão de ações *(opcional — quando PostgreSQL estiver habilitado)*
- Se PostgreSQL estiver **desabilitado**, exibir modo somente leitura analítica (sem usar `localStorage` como banco de produção).
- Se PostgreSQL estiver **habilitado** (`-EnablePostgres`), persistir via `client.data` do Rayfin com `@authenticated('*')`.

## Restrições obrigatórias (Power BI Pro)

- Seguir integralmente `standards/fabric-app-rules.md`.
- No `rayfin/rayfin.yml`:
  - `services.data.enabled: false` (padrão somente leitura) **ou** `enabled: true` + `dialect: postgresql` (quando `-EnablePostgres`).
  - `services.storage.enabled: false`
  - `services.functions.enabled: false`
  - `services.staticHosting.assetAccess: protected`
- Publicar via `.\scripts\deploy-fabric-app.ps1 -SourceFolder "app-personalizado" -ConnectSemanticModel`.

## Critérios de aceite

1. Os indicadores exibidos em produção batem exatamente com o relatório Power BI na mesma seleção de filtros.
2. Erros de permissão ou ausência de conector são exibidos claramente (sem fallback silencioso para mock).
3. Quando PostgreSQL está habilitado, registros permanecem salvos após recarregar/reabrir o app.
4. Permissões de leitura do modelo (incluindo RLS) são respeitadas via autenticação delegada.
5. O app é publicado e validado no workspace `{{WORKSPACE_NAME}}` em modo `{{LICENSE_MODE}}`.
