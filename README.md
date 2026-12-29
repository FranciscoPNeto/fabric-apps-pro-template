# Fabric Apps Pro Template

Template reutilizável para criar, visualizar e publicar **Fabric Apps** conectados a modelos semânticos do Power BI usando apenas licenças **Power BI Pro** *(sem necessidade de capacidade Fabric dedicada ou trial)*.

Este repositório **não contém modelos semânticos nem dados de clientes** — ele reúne apenas a base, os scripts e as diretrizes para você gerar quantos apps quiser localmente.

---

## Escolha o seu caminho

Você pode usar este template de **dois jeitos independentes** (ou combinar os dois no mesmo projeto):

| | Caminho 1 — Com Agente de IA *(IDE ou API)* | Caminho 2 — 100% via Terminal *(sem agente)* |
| --- | --- | --- |
| **Ideal para** | Criar layouts personalizados (ex.: a partir de um print de referência), telas sob medida e integrações específicas | Gerar rapidamente um app padrão funcional e publicar direto pelo terminal |
| **Precisa de IA?** | Sim (Antigravity, Cursor, Copilot, Claude Code, Codex ou agente via API) | Não |
| **Pasta de saída** | `apps/<nome>/app-personalizado/` *(preserva o genérico)* | `apps/<nome>/app/` |
| **Publicação** | Agente prepara e roda (ou você roda) `deploy-fabric-app.ps1` | `deploy-fabric-app.ps1` (Rayfin + PostgreSQL) |

---

## Pré-requisitos

### Na sua máquina
- **Windows PowerShell 5.1+** *(ou PowerShell 7+)*
- **Git**
- **Python 3** (para extrair metadados e gerar o app padrão)
- **Node.js >= 22** *(necessário apenas para a etapa de deploy com Rayfin)*

### No Power BI (uma única vez por tenant)
Em **Admin portal → Tenant settings**:
1. Habilitar **Fabric Apps** para os usuários/grupos necessários.
2. Habilitar **PostgreSQL database (preview)**.
3. Ter o **modelo semântico publicado** no seu workspace **Power BI Pro**.

---

## Como começar (comum aos dois caminhos)

```powershell
git clone https://github.com/FranciscoPNeto/fabric-apps-pro-template.git
cd fabric-apps-pro-template
```

> Todos os comandos abaixo assumem que o terminal está na **raiz do repositório** (`fabric-apps-pro-template`).

---

## Caminho 1 — Usar com Agente de IA (IDE ou API)

### 1. Abra o repositório no seu agente
- **Na IDE:** abra a pasta `fabric-apps-pro-template` no Antigravity, Cursor, GitHub Copilot, Claude Code, Codex ou similar. O arquivo [AGENTS.md](AGENTS.md) já orienta o agente automaticamente sobre as regras do Power BI Pro.
- **Via API:** passe [AGENTS.md](AGENTS.md) como contexto/instrução de sistema junto com `apps/<nome>/PROMPT.md`, `apps/<nome>/MODEL_METADATA.md` e `apps/<nome>/standards/`.

### 2. Crie a base do projeto (você ou o agente)
```powershell
.\scripts\new-fabric-app-pro.ps1 -Name "meu-app" -WorkspaceName "Meu-Workspace" -ModelPath "C:\caminho\meu-relatorio.pbip"
```

### 3. Copie e cole este prompt para o agente
```text
Leia AGENTS.md, apps/meu-app/PROMPT.md, apps/meu-app/MODEL_METADATA.md e todos os arquivos em apps/meu-app/standards/.
Crie um Fabric App personalizado em apps/meu-app/app-personalizado/ seguindo o estilo visual que vou anexar (ou o design-system.md).
Respeite todas as regras de Power BI Pro (sem Rayfin Functions, sem File Storage e com services.data.dialect: postgresql no rayfin.yml).
```

### 4. Publique no Power BI Pro
Peça para o agente publicar ou rode você mesmo no terminal:
```powershell
.\apps\meu-app\scripts\deploy-fabric-app.ps1 -SourceFolder "app-personalizado"
```

---

## Caminho 2 — Rodar 100% via Terminal (sem agente)

Você consegue ir do `.pbip`/`.pbit` até o app publicado no Power BI **só com comandos de terminal**:

### 1. Criar o projeto e extrair metadados do modelo
```powershell
.\scripts\new-fabric-app-pro.ps1 -Name "meu-app" -WorkspaceName "Meu-Workspace" -ModelPath "C:\caminho\meu-relatorio.pbip"
```
- Se omitir `-WorkspaceName`, o script pergunta interativamente no terminal.
- Se omitir `-SemanticModelName`, o script detecta automaticamente pelo `.pbip` / `.SemanticModel` / `.pbit`.
- **Atalho:** adicione `-GenerateGeneric -Open` ao comando acima para já gerar e abrir o app padrão na mesma etapa!

### 2. Gerar e visualizar o app padrão (genérico)
```powershell
.\apps\meu-app\scripts\generate-generic-app.ps1 -Open
```
Gera uma interface limpa em `apps\meu-app\app\` com tema Claro/Escuro, KPIs, explorador de tabelas com seleção de colunas, busca, paginação, exportação CSV, catálogo do modelo e gestão de ações (com `sql/schema.sql` pronto para PostgreSQL).

### 3. Publicar no Power BI Pro (Rayfin + PostgreSQL)
```powershell
.\apps\meu-app\scripts\deploy-fabric-app.ps1
```
O script faz tudo automaticamente:
1. Cria (ou reutiliza) o projeto oficial `@microsoft/rayfin` em `apps\meu-app\deploy\<modelo>`.
2. Sincroniza os arquivos do frontend para `packages\frontend`.
3. Ajusta `rayfin\rayfin.yml` para **Power BI Pro** (`services.data.enabled: true`, **`dialect: postgresql`**, `storage` e `functions` desabilitados).
4. Roda `npm run build:fabric` e `npm run rayfin:up`.

> **Dicas úteis do `deploy-fabric-app.ps1`:**
> - `-DryRun` — simula e mostra exatamente o que seria feito, sem alterar nada.
> - `-DevOnly` — sobe localmente (`npm run dev`) para testar antes de publicar.
> - `-SourceFolder "app-personalizado"` — publica a versão personalizada em vez de `app/`.
> - `-SkipPostgres` — publica apenas o frontend, sem habilitar banco de dados.

### 4. Finalizar no portal do Power BI
1. Acesse [app.powerbi.com](https://app.powerbi.com) → abra seu workspace → clique no item do tipo **Aplicativo**.
2. Em **Banco de dados**, confirme o PostgreSQL integrado *(ele fica dentro do Aplicativo, não como item separado no workspace)* e execute `apps\meu-app\app\sql\schema.sql`.
3. Em **Conectores**, vincule o modelo semântico com **autenticação delegada**.
4. Valide tudo seguindo `_template-pro\standards\deploy-checklist.md`.

---

## Manter app genérico e personalizado juntos

Você pode manter as duas versões no mesmo projeto sem sobrescrever nada:
- `apps/meu-app/app/` → versão **genérica** (pode rodar `generate-generic-app.ps1 -Force` à vontade)
- `apps/meu-app/app-personalizado/` → versão **personalizada** (criada pelo agente)

Na hora do deploy, basta escolher qual pasta enviar:
```powershell
.\apps\meu-app\scripts\deploy-fabric-app.ps1                                  # envia app/
.\apps\meu-app\scripts\deploy-fabric-app.ps1 -SourceFolder "app-personalizado" # envia app-personalizado/
```

---

## Formatos do Power BI suportados

- **`.pbip` (TMDL):** recomendado (texto puro, leitura completa de tabelas, colunas, medidas DAX, relacionamentos e páginas).
- **`.pbit`:** suportado diretamente (`DataModelSchema` + `Report/Layout`).
- **`.pbix`:** formato binário. Abra no Power BI Desktop e use **Arquivo → Salvar como** para exportar como `.pbit` ou `.pbip`.

---

## Segurança e privacidade (`.gitignore`)

Por padrão, este repositório ignora:
- `apps/*` *(exceto `apps/.gitkeep`)* e `deploy/`
- `**/*.pbip`, `**/*.pbit`, `**/*.pbix`, `**/*.abf`, `**/*.SemanticModel/`, `**/*.Report/`
- `.env`, `.env.local`, `**/rayfin/.env`, `**/rayfin/.project.json`, `**/rayfin/.lockfile.json`
- `node_modules/`, `dist/`, `build/`, `__pycache__/`

Assim você pode criar quantos apps e modelos de clientes quiser localmente **sem risco de enviá-los ao GitHub**.

---

## Estrutura do repositório

```text
.
├── AGENTS.md                        # Instruções automáticas para agentes de IA
├── README.md                        # Este guia (Caminho 1: Agente | Caminho 2: Terminal)
├── .gitignore                       # Bloqueia apps gerados, modelos Power BI e segredos
├── scripts/
│   └── new-fabric-app-pro.ps1       # Cria um novo projeto em apps/<nome>
├── _template-pro/                   # Template base copiável (Power BI Pro)
│   ├── README.md
│   ├── PROMPT.md
│   ├── .gitignore
│   ├── standards/                   # Regras Power BI Pro, design system e checklist
│   ├── scripts/
│   │   ├── extract_metadata.py      # Extrai metadados (.pbip / .pbit)
│   │   ├── generate_generic_app.py  # Gerador do app padrão
│   │   ├── generate-generic-app.ps1 # Wrapper PowerShell do gerador
│   │   └── deploy-fabric-app.ps1    # Deploy Rayfin + PostgreSQL via terminal
│   ├── model/                       # Onde entra o .pbip ou .pbit de cada projeto
│   └── app/                         # Onde o app padrão é gerado
└── apps/                            # Projetos criados localmente (ignorados pelo Git)
```

---

## Troubleshooting rápido

- **Erro `O termo '.\scripts\new-fabric-app-pro.ps1' não é reconhecido`:** confirme que seu terminal está na raiz do repositório (`fabric-apps-pro-template`) e não em uma subpasta.
- **Erro `Pro data requires an explicitly configured PostgreSQL dialect`:** no modo **Power BI Pro**, o `rayfin/rayfin.yml` precisa ter `services.data.dialect: postgresql`. O script `deploy-fabric-app.ps1` já aplica isso automaticamente.
- **Não vejo o banco de dados na lista do workspace:** o PostgreSQL integrado do Fabric App não aparece como item separado; abra o item do tipo **Aplicativo** e clique em **Banco de dados** no menu lateral esquerdo.
- **Acentos quebrados ou erro de string no Windows PowerShell 5.1:** todos os `.ps1` deste repositório devem ser salvos em **UTF-8 com BOM**.
