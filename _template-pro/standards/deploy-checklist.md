# Checklist de Pré-requisitos, Deploy e Validação

## 1. Pré-requisitos no Tenant e na Máquina
- [ ] **Fabric Apps** habilitado em **Admin portal → Tenant settings**.
- [ ] **Semantic Model Execute Queries REST API** habilitado em **Admin portal → Tenant settings**.
- [ ] **PostgreSQL database (preview)** habilitado *(necessário apenas quando usar `-EnablePostgres`)*.
- [ ] Workspace alvo criado com o licenciamento esperado (**Power BI Pro**).
- [ ] Ferramentas locais: **Python 3**, **Node.js >= 22.19.0**, **Git**, **PowerShell 5.1+**.

## 2. Modelo Semântico e Metadados
- [ ] Modelo atualizado e publicado no workspace correto com permissão **Read + Build**.
- [ ] `MODEL_METADATA.md` e `model-metadata.json` extraídos da versão mais recente (sem ambiguidade entre modelos).
- [ ] `.\tests\run-tests.ps1` executado sem erros (quando houver alterações no template).

## 3. Configuração Rayfin e Deploy (Power BI Pro)
- [ ] `rayfin/rayfin.yml` mantém `storage.enabled: false`, `functions.enabled: false` e `staticHosting.assetAccess: protected`.
- [ ] Se **somente leitura**: `services.data.enabled: false` (sem `dialect`).
- [ ] Se **com PostgreSQL**: `services.data.enabled: true` **e** `services.data.dialect: postgresql`.
- [ ] Conector `fabric-semanticmodel` registrado com `auth.type: delegated` e `operations: [executeQuery]`.
- [ ] `deploy-fabric-app.ps1` concluiu `typecheck`, `build:fabric` e `rayfin up --json` com `status: succeeded` (ou `success`) e `readiness.status: ready`.

## 4. Banco de Dados no Power BI *(quando `-EnablePostgres`)*
> O PostgreSQL integrado **não aparece como item separado** no workspace — ele fica dentro do próprio item **Aplicativo**.

- [ ] No workspace, abrir o item do tipo **Aplicativo** → menu lateral **Banco de dados** e confirmar associação do PostgreSQL.

## 5. Validação funcional pós-deploy
- [ ] **Autenticação delegada:** usuário não autenticado é redirecionado para login (Entra ID).
- [ ] **Conferência de números:** comparar KPIs exibidos no app com o relatório Power BI na mesma seleção de filtros.
- [ ] **RLS / Permissões negativas:** testar com conta sem acesso ao modelo e confirmar bloqueio (`401`/`403`) sem fallback para dados simulados.
- [ ] **Persistência *(se PostgreSQL habilitado)*:** criar, recarregar página, atualizar status e excluir registro confirmando persistência no banco.
