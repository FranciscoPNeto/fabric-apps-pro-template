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

- Para preservar o aplicativo padrão gerado em `app/`, construa a versão personalizada em **`app-personalizado/`** (ou em `app/` caso queira substituir o padrão).
- Para publicar qualquer uma das pastas via terminal, utilize:
  ```powershell
  .\scripts\deploy-fabric-app.ps1 -SourceFolder "app-personalizado"
  ```

## Objetivo de negócio

<!-- Descreva em 2-4 linhas qual decisão ou ação o usuário deve tomar a partir dos dados do modelo semântico. -->
Permitir que usuários de negócio analisem os indicadores do modelo semântico `{{SEMANTIC_MODEL_NAME}}` e registrem/acompanhem ações diretamente no mesmo aplicativo.

## Requisitos funcionais

### Tela 1 — Visão analítica (leitura do modelo semântico)
- Exibir os principais KPIs diretamente das medidas DAX documentadas em `MODEL_METADATA.md`.
- Disponibilizar filtros principais (ex.: competência/período e dimensão de negócio).
- Exibir lista/tabela ranqueada para seleção de um item ou entidade de negócio.
- Permitir iniciar um registro de ação a partir do item selecionado.

### Tela 2 — Gestão de ações (persistência em PostgreSQL)
- Listar registros persistidos no banco PostgreSQL integrado do Fabric App.
- Permitir filtrar por entidade, período de referência e status.
- Permitir criação e atualização de status por usuários autorizados.
- Garantir persistência após recarregar/reabrir o aplicativo.

## Restrições e padrões obrigatórios

- Seguir integralmente `standards/fabric-app-rules.md` (não duplicar DAX no frontend, usar autenticação delegada, respeitar limites do modo `{{LICENSE_MODE}}`).
- No `rayfin/rayfin.yml`, quando habilitar banco de dados no modo `Power BI Pro`, configurar explicitamente `services.data.enabled: true` **e** `services.data.dialect: postgresql` (com `storage.enabled: false` e `functions.enabled: false`).
- Seguir integralmente `standards/design-system.md` (textos em português do Brasil, visual limpo e enterprise).
- Não adicionar funcionalidades fora do escopo definido sem aprovação prévia.

## Critérios de aceite

1. Os indicadores exibidos no app batem exatamente com o relatório Power BI na mesma seleção de filtros.
2. Os registros criados permanecem salvos no PostgreSQL após atualizar e reabrir o app.
3. Permissões de leitura do modelo e gravação de dados são respeitadas (usuário sem acesso é bloqueado).
4. O app é publicado e testado no workspace `{{WORKSPACE_NAME}}` respeitando o modo `{{LICENSE_MODE}}` (via `deploy-fabric-app.ps1` ou `npm run build:fabric` + `npm run rayfin:up`).
5. A pasta publicada documenta setup local, configuração, deploy e limitações conhecidas.
