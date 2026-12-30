# Fabric Apps Pro Template

Template reutilizável para criar, visualizar e publicar **Fabric Apps** conectados a um modelo semântico do Power BI usando licenças **Power BI Pro** *(sem capacidade Fabric dedicada ou trial)* e a arquitetura oficial **Rayfin v2.2.0**.

Este repositório **não contém modelos semânticos, relatórios nem dados de clientes** — ele reúne apenas a base, os scripts, os testes automatizados e as diretrizes para você gerar seus aplicativos localmente, passo a passo.

---

## Passo 1 — Preparar o ambiente (Pré-requisitos)

### O que você precisa instalar manualmente na máquina
- **Windows PowerShell 5.1+** *(já vem instalado no Windows; também funciona no PowerShell 7+)*
- **Git**
- **Python 3** *(extração de metadados, geração do app e atualização segura de `rayfin.yml`)*
- **Node.js >= 22.19.0** *(inclui `npm` e `npx`; exigido pelo Rayfin v2.2.0)*

### O que você NÃO precisa instalar manualmente (Rayfin)
Você **não** precisa instalar o Rayfin manualmente nem criar um projeto Rayfin antes de começar. O próprio script de deploy (`deploy-fabric-app.ps1`) realiza **automaticamente** a instalação e configuração do **Rayfin v2.2.0** (`@microsoft/create-rayfin@2.2.0`), criando o projeto em `apps/<nome>/deploy/<app>` e instalando os packs oficiais necessários (`connectors`, `analytics` e, quando habilitado, `data-modeling`).

### Configuração única no Power BI (por tenant)
Em **Admin portal → Tenant settings**:
1. Habilitar **Fabric Apps** para os usuários/grupos necessários.
2. Habilitar **Semantic Model Execute Queries REST API** *(necessário para o conector `fabric-semanticmodel`)*.
3. Habilitar **PostgreSQL database (preview)** *(apenas se você for usar `-EnablePostgres`)*.
4. Ter o **modelo semântico publicado** em um workspace **Power BI Pro** (usuários precisam de permissão **Read + Build**).

### Formato do arquivo do modelo Power BI
- **`.pbip` (TMDL):** recomendado *(texto puro, lê tabelas, colunas, medidas DAX multilinha, relacionamentos e páginas)*.
- **`.pbit`:** suportado diretamente *(`DataModelSchema` + `Report/Layout`)*.
- **`.pbix`:** formato binário — abra no Power BI Desktop e exporte como **`.pbit`** ou **`.pbip`**.

---

## Passo 2 — Clonar o repositório

```powershell
git clone https://github.com/FranciscoPNeto/fabric-apps-pro-template.git
cd fabric-apps-pro-template
```

> Todos os comandos abaixo assumem que o terminal está na **raiz do repositório**.

---

## Passo 3 — Criar e publicar o aplicativo

Você pode seguir por um dos dois caminhos abaixo:

| | Caminho 1 — Com Agente de IA *(IDE ou API)* | Caminho 2 — 100% via Terminal *(sem agente)* |
| --- | --- | --- |
| **Ideal para** | Layouts personalizados, telas sob medida e regras de negócio específicas | Gerar rapidamente um app padrão conectado ao modelo semântico e publicar pelo terminal |
| **Precisa de IA?** | Sim *(Antigravity, Cursor, Copilot, Claude Code, Codex ou agente via API)* | Não |
| **Pasta de saída** | `apps/<nome>/app-personalizado/` *(preserva o padrão em `app/`)* | `apps/<nome>/app/` *(preview local + `rayfin-app/` de produção)* |
| **Publicação** | `deploy-fabric-app.ps1 -SourceFolder "app-personalizado" -ConnectSemanticModel` | `deploy-fabric-app.ps1 -ConnectSemanticModel` *(adicione `-EnablePostgres` se quiser banco)* |

---

### Caminho 1 — Com Agente de IA (IDE ou API)

1. **Abra o repositório no seu agente** *(Antigravity, Cursor, Copilot, Claude Code, Codex ou via API enviando [AGENTS.md](AGENTS.md) como contexto)*.
2. **Crie a base do projeto:**
   ```powershell
   .\scripts\new-fabric-app-pro.ps1 -Name "meu-app" -WorkspaceName "Meu-Workspace" -ModelPath "C:\caminho\meu-relatorio.pbip"
   ```
3. **Envie este prompt para o agente:**
   ```text
   Leia AGENTS.md, apps/meu-app/PROMPT.md, apps/meu-app/MODEL_METADATA.md e todos os arquivos em apps/meu-app/standards/.
   Crie um Fabric App personalizado em apps/meu-app/app-personalizado/ seguindo a arquitetura oficial Rayfin v2.2.0 (conector fabric-semanticmodel com autenticação delegada, sem duplicar DAX no frontend e sem fallback para dados simulados em produção).
   ```
4. **Publique no Power BI Pro:**
   ```powershell
   .\apps\meu-app\scripts\deploy-fabric-app.ps1 -SourceFolder "app-personalizado" -ConnectSemanticModel
   ```

---

### Caminho 2 — 100% via Terminal (sem agente)

#### 1. Criar o projeto e extrair metadados
```powershell
.\scripts\new-fabric-app-pro.ps1 -Name "meu-app" -WorkspaceName "Meu-Workspace" -ModelPath "C:\caminho\meu-relatorio.pbip" -GenerateGeneric -Open
```
- Se omitir `-WorkspaceName`, o script pergunta interativamente.
- Se houver **múltiplos modelos** na pasta informada em `-ModelPath`, o script interrompe e lista as opções *(evita seleção silenciosa do modelo errado)*.
- Caches locais (`cache.abf`, `localSettings.json`) são removidos automaticamente da cópia em `model/`.
- A flag `-Open` abre a prévia local (`app/index.html`) no navegador com dados simulados claramente identificados.

#### 2. Publicar no Power BI Pro (Rayfin v2.2.0)

```powershell
# Cenário A — Somente leitura analítica (sem PostgreSQL, padrão)
.\apps\meu-app\scripts\deploy-fabric-app.ps1 -ConnectSemanticModel

# Cenário B — Leitura analítica + Gestão de Ações em PostgreSQL
.\apps\meu-app\scripts\deploy-fabric-app.ps1 -ConnectSemanticModel -EnablePostgres

# Republicar desligando PostgreSQL em um projeto Rayfin reutilizado
.\apps\meu-app\scripts\deploy-fabric-app.ps1 -SkipPostgres

# Apenas simular (não cria projeto nem altera a nuvem)
.\apps\meu-app\scripts\deploy-fabric-app.ps1 -DryRun -ConnectSemanticModel

# Testar localmente com Vite / Rayfin dev
.\apps\meu-app\scripts\deploy-fabric-app.ps1 -DevOnly
```

#### O que o `deploy-fabric-app.ps1` faz automaticamente
1. Valida **Node.js `>= 22.19.0`** e rejeita combinações conflitantes (`-EnablePostgres` + `-SkipPostgres`).
2. Cria ou reutiliza o projeto oficial **`@microsoft/create-rayfin@2.2.0`** em `apps/<nome>/deploy/<app>` *(instalando o Rayfin v2.2.0 automaticamente)*.
3. Instala os packs oficiais `connectors`, `analytics` *(e `data-modeling` apenas quando `-EnablePostgres`)*.
4. Registra o conector `fabric-semanticmodel` (`executeQuery`, `auth.type: delegated`) e instala os pacotes do conector no workspace `@rayfin-app/frontend`. A busca exige correspondência exata do modelo no workspace informado; resultados ausentes ou ambíguos interrompem o deploy. Para desambiguar, informe `-WorkspaceId` e `-SemanticModelId`. O bundle de produção aceita apenas um conector de modelo semântico.
5. Sincroniza os arquivos limpos *(removendo obsoletos de deploys anteriores)*.
6. Atualiza `rayfin/rayfin.yml` de forma idempotente via `patch_rayfin_yml.py` *(forçando `storage: false`, `functions: false`, `assetAccess: protected` e `dialect: postgresql` apenas quando habilitado)*.
7. Executa `npm run typecheck`, `npm run build:fabric` e `npx rayfin up --json`, validando `status` e `readiness`.

---

## Passo 4 — Autenticação no Rayfin (login inicial e troca de conta ou tenant)

Na **primeira publicação**, se ainda não houver sessão ativa do Rayfin, o próprio comando `npx rayfin up` inicia o fluxo de autenticação interativa no navegador.

Quando você quiser autenticar antes, conferir qual conta está conectada ou **trocar de conta/tenant**, execute os comandos abaixo dentro da pasta do projeto Rayfin gerado (`apps/<nome>/deploy/<app>`):

```powershell
cd apps\meu-app\deploy\meu-app

# Autenticar uma conta Microsoft (abre o navegador com seletor de contas)
npx rayfin login

# Verificar a autenticação atual
npx rayfin login status

# Encerrar a sessão atual (limpa as credenciais em cache local)
npx rayfin logout
```

> **Como publicar em outro ambiente (outra conta ou tenant):** encerre a sessão atual com `npx rayfin logout` e execute `npx rayfin login` novamente para autenticar com a conta desejada. O navegador exibe o seletor de contas Microsoft — não é necessário informar Tenant ID.

*(Ao terminar, volte para a raiz do repositório com `cd ..\..\..` antes de executar novamente os scripts em `.\apps\`.)*

---

## Passo 5 — Validar o aplicativo no Power BI

1. Acesse [app.powerbi.com](https://app.powerbi.com) → abra o seu workspace → clique no item do tipo **Aplicativo**.
2. Se você usou `-EnablePostgres`, confirme o banco integrado no menu lateral **Banco de dados** *(ele não aparece como item separado no workspace)*.
3. Valide os itens do checklist em [`_template-pro/standards/deploy-checklist.md`](_template-pro/standards/deploy-checklist.md).

---

## Como funciona: Preview local vs. Produção (dados reais)

O `generate_generic_app.py` separa claramente os dois modos:

- **Preview (`app/index.html`):** visualização local rápida com **dados simulados claramente identificados**, sem precisar de login ou deploy.
- **Produção (`app/rayfin-app/`):** aplicação React + Vite oficial do **Rayfin v2.2.0** que usa:
  - Autenticação delegada via `<AuthGate>` (Microsoft Entra ID).
  - Conector oficial **`fabric-semanticmodel`** (`executeQuery`, `auth.type: delegated`, respeitando **RLS** e permissões do usuário).
  - **Zero fallback silencioso:** se o conector não estiver configurado ou retornar erro, o app exibe um estado informativo claro *(nunca substitui dados reais por valores simulados)*.
  - Schema seguro (`model-schema.json`) sem `previewRows`, sem objetos ocultos, sem expressões DAX brutas e sem IDs de workspace/item.
  - **PostgreSQL opcional:** desabilitado por padrão *(apps somente leitura analítica)*; habilite com `-EnablePostgres` quando precisar de persistência transacional (`FabricAppAction` com `@authenticated('*')`).

---

## Testes automatizados

Para validar scripts PowerShell (UTF-8 BOM + parser), versão fixada `@microsoft/rayfin@2.2.0`, extração `.pbip`/`.pbit`, rejeição de ambiguidade, geração Preview/Produção, privacidade do schema e patching idempotente de `rayfin.yml`:

```powershell
.\tests\run-tests.ps1
```

---

## Segurança e privacidade (`.gitignore`)

O repositório ignora automaticamente arquivos locais, modelos de clientes e credenciais para que nada sensível seja versionado:
- `apps/*` *(exceto `apps/.gitkeep`)*, `deploy/`, `report-*/`
- `**/*.pbip`, `**/*.pbit`, `**/*.pbix`, `**/*.abf`, `**/*.SemanticModel/`, `**/*.Report/`, `**/.pbi/cache.abf`, `**/.pbi/localSettings.json`
- `.env`, `.env.local`, `.env.*.local`, `*.local.json`, `*.secret`
- `**/rayfin/.env`, `**/rayfin/.temp/`, `**/rayfin/.project.json`, `**/rayfin/.lockfile.json`, `**/rayfin/.deployments.json`, `**/rayfin/.deployments.json.lock`, `**/rayfin/connectors/*/metadata.json`
- `node_modules/`, `dist/`, `build/`, `.vite/`, `__pycache__/`

---

## Estrutura do repositório

```text
.
├── AGENTS.md                        # Instruções automáticas para agentes de IA
├── README.md                        # Guia sequencial (preparação até publicação)
├── .gitignore                       # Bloqueia modelos, apps gerados e segredos
├── scripts/
│   └── new-fabric-app-pro.ps1       # Scaffold em apps/<nome> com detecção segura
├── tests/
│   ├── run-tests.ps1                # Runner de validação (PS1 + Python + DryRun)
│   ├── test_extract_metadata.py     # Testes de extração PBIP/PBIT/ambiguidade
│   ├── test_generate_generic_app.py # Testes de Preview/Produção e patch_rayfin_yml
│   └── test_resolve_semantic_model.py # Testes de resolução exata do modelo semântico
├── _template-pro/                   # Template base copiável (Power BI Pro)
│   ├── README.md
│   ├── PROMPT.md
│   ├── .gitignore
│   ├── standards/                   # Regras Power BI Pro, design system e checklist
│   ├── scripts/
│   │   ├── extract_metadata.py      # Extrator PBIP/TMDL e PBIT
│   │   ├── generate_generic_app.py  # Gerador Preview + rayfin-app/ (Produção)
│   │   ├── rayfin_templates.py      # Templates React/TS/DAX/Data oficiais Rayfin
│   │   ├── patch_rayfin_yml.py      # Patcher idempotente de rayfin.yml
│   │   ├── resolve_semantic_model.py # Resolução exata e sem ambiguidade do modelo
│   │   ├── generate-generic-app.ps1 # Wrapper PowerShell do gerador
│   │   └── deploy-fabric-app.ps1    # Deploy oficial Rayfin v2.2.0 via terminal
│   ├── model/
│   └── app/
└── apps/                            # Projetos criados localmente (ignorados pelo Git)
```

---

## Troubleshooting rápido

- **Sessão expirada ou erro ao acessar outro tenant/workspace:** dentro de `apps/<nome>/deploy/<app>`, execute `npx rayfin logout`, depois `npx rayfin login` com a conta correta e confirme com `npx rayfin login status`.
- **Erro `Pro data requires an explicitly configured PostgreSQL dialect`:** no modo **Power BI Pro**, ao habilitar banco (`-EnablePostgres`), o `rayfin.yml` exige `services.data.dialect: postgresql` *(aplicado automaticamente por `patch_rayfin_yml.py`)*.
- **Erro `401 GroupNotAccessible` ao consultar o modelo:** verifique se o usuário possui permissão **Read + Build** no modelo semântico e se a configuração *Semantic Model Execute Queries REST API* está habilitada no Admin portal.
- **Não vejo o PostgreSQL na lista do workspace:** o banco integrado fica **dentro** do item **Aplicativo** → menu **Banco de dados**.
- **Erro ao selecionar modelo em pasta com múltiplos arquivos:** informe o caminho exato do `.pbip`, `.pbit` ou pasta `.SemanticModel` via `-ModelPath`.
- **Acentos quebrados no Windows PowerShell 5.1:** mantenha todos os `.ps1` salvos em **UTF-8 com BOM**.
