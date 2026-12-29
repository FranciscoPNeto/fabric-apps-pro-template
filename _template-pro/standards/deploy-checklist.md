# Checklist de Pré-requisitos, Deploy e Validação

## 1. Pré-requisitos no Tenant e na Máquina
- [ ] **Fabric Apps** habilitado no **Admin portal → Tenant settings** para os usuários/grupos necessários.
- [ ] **PostgreSQL database (preview)** habilitado em **Admin portal → Tenant settings**.
- [ ] Workspace alvo criado com o licenciamento esperado (ex.: **Power BI Pro**).
- [ ] Ferramentas locais instaladas: **Python 3**, **Node.js >= 22**, **Git** e **PowerShell 5.1+**.

## 2. Modelo Semântico
- [ ] Relatório/modelo atualizado no Power BI Desktop (parâmetro `Path` ou fontes ajustadas, se aplicável).
- [ ] Publicado no workspace correto com o nome esperado em `app-config.json` / `PROMPT.md`.
- [ ] `MODEL_METADATA.md` e `model-metadata.json` gerados a partir da versão mais recente do modelo.

## 3. Configuração Rayfin e Deploy (Power BI Pro)
- [ ] `rayfin/rayfin.yml` possui `services.data.enabled: true` **e** `services.data.dialect: postgresql`.
- [ ] `rayfin/rayfin.yml` mantém `services.storage.enabled: false` e `services.functions.enabled: false`.
- [ ] Deploy executado via terminal com `.\scripts\deploy-fabric-app.ps1` *(ou `npm run build:fabric` + `npm run rayfin:up` dentro de `deploy/<app>`)*.

## 4. Banco de Dados e Conectores no Power BI
> **Importante:** o PostgreSQL integrado **não aparece como item separado** na lista do workspace — ele fica dentro do próprio item **Aplicativo**.

- [ ] No workspace, abrir o item do tipo **Aplicativo** → menu lateral **Banco de dados** e confirmar que o PostgreSQL está associado.
- [ ] Executar o script `sql/schema.sql` (ex.: `app\sql\schema.sql`) para criar as tabelas necessárias.
- [ ] No menu lateral **Conectores**, vincular o modelo semântico com **autenticação delegada**.

## 5. Validação funcional pós-deploy
- [ ] **Conferência de números:** comparar todos os KPIs do app com o relatório Power BI usando exatamente os mesmos filtros.
- [ ] **Fluxo de criação:** criar um registro de ação para uma entidade selecionada.
- [ ] **Fluxo de atualização:** alterar o status de um registro existente.
- [ ] **Persistência:** atualizar a página, fechar e reabrir o app e confirmar que os dados continuam salvos no PostgreSQL.
- [ ] **Segurança e permissões:**
  - [ ] Testar com conta autorizada (acesso ao app e ao modelo semântico).
  - [ ] Testar com conta sem permissão no modelo ou sem permissão de escrita e confirmar bloqueio adequado.
