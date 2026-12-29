# {{APP_NAME}} — Fabric App (Power BI Pro)

Projeto criado a partir de `_template-pro/` para publicar **Fabric Apps** compatíveis com **Power BI Pro** (sem capacidade Fabric dedicada ou trial).

## Configuração do projeto

- **App:** `{{APP_NAME}}`
- **Workspace Power BI:** `{{WORKSPACE_NAME}}`
- **Modelo Semântico:** `{{SEMANTIC_MODEL_NAME}}`
- **Modo de Licença:** `{{LICENSE_MODE}}`

## Passo a passo

### 1. Adicionar o modelo do Power BI *(automático se você usou `-ModelPath`)*
- Coloque o arquivo `.pbit` ou as pastas do projeto `.pbip` (`*.pbip`, `*.SemanticModel`, `*.Report`) dentro de `model/`.
- Se você tiver apenas um `.pbix`, abra no Power BI Desktop e use **Arquivo → Salvar como** para exportar como `.pbit` ou `.pbip`.

### 2. Extrair metadados do modelo *(automático se você usou `-ModelPath`)*
```powershell
python .\scripts\extract_metadata.py
```
Arquivos gerados:
- `MODEL_METADATA.md` — documentação legível (tabelas, colunas, medidas DAX, relacionamentos e páginas).
- `model-metadata.json` — versão estruturada em JSON para scripts e automações.

### 3. Escolher como construir a interface

> Você pode manter **as duas versões lado a lado** sem uma sobrescrever a outra:
> - `app/` → versão **padrão / genérica** (gerada por script)
> - `app-personalizado/` → versão **personalizada** (gerada por agente de IA)

#### Caminho A — Com Agente de IA (Personalizado / IDE ou API)
1. Edite [PROMPT.md](PROMPT.md) com o objetivo de negócio, KPIs e telas desejadas (opcionalmente anexe um print de referência visual).
2. Peça ao seu agente de IA:
   > *"Leia `PROMPT.md`, `MODEL_METADATA.md` e `standards/` e crie o Fabric App em `app-personalizado/` (ou em `app/` se não quiser manter o genérico)."*

#### Caminho B — 100% via Terminal (Padrão / Genérico)
```powershell
.\scripts\generate-generic-app.ps1 -Open
```
*Opções úteis:* `-Open` abre `app\index.html` no navegador; `-Force` sobrescreve arquivos existentes em `app/`.

### 4. Publicar no Power BI Pro (via terminal)
O script `deploy-fabric-app.ps1` cria/reaproveita o projeto Rayfin em `deploy/`, sincroniza o frontend, ativa o PostgreSQL com `dialect: postgresql` (obrigatório no modo **Power BI Pro**) e executa o build + deploy:

```powershell
# Publicar o app genérico (pasta app/)
.\scripts\deploy-fabric-app.ps1

# Publicar o app personalizado (pasta app-personalizado/)
.\scripts\deploy-fabric-app.ps1 -SourceFolder "app-personalizado"

# Apenas simular sem alterar nada
.\scripts\deploy-fabric-app.ps1 -DryRun

# Subir apenas localmente com Vite / Rayfin dev
.\scripts\deploy-fabric-app.ps1 -DevOnly
```

### 5. Finalizar e validar no Power BI
1. Publique o modelo semântico no workspace `{{WORKSPACE_NAME}}` com o nome `{{SEMANTIC_MODEL_NAME}}`.
2. Abra o workspace `{{WORKSPACE_NAME}}` → clique no item **Aplicativo** (`{{SEMANTIC_MODEL_NAME}}`):
   - Em **Banco de dados**, confirme o PostgreSQL integrado e execute `app\sql\schema.sql` (se aplicável).
   - Em **Conectores**, conecte ao modelo semântico com **autenticação delegada**.
3. Conclua o checklist em [standards/deploy-checklist.md](standards/deploy-checklist.md).
