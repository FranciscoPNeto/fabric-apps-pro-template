# Padrões Técnicos — Fabric Apps (Power BI Pro)

Estas regras valem para todos os Fabric Apps construídos a partir de `_template-pro/` com foco em **workspaces Power BI Pro**.

## 1. SDK e arquitetura base
- Utilizar a versão mais recente compatível do **Rayfin SDK** (`@microsoft/create-rayfin` / `@microsoft/rayfin-cli`).
- Inspecionar a configuração existente do projeto (`rayfin/rayfin.yml`) e a versão instalada do SDK antes de implementar alterações.
- Seguir a documentação oficial da Microsoft para autenticação, autorização, banco de dados e deploy de Fabric Apps.
- Manter configurações específicas do ambiente local (IDs de workspace, tokens, `.env`, `rayfin/.project.json`, `rayfin/.lockfile.json`, pasta `deploy/`) em arquivos locais ignorados pelo Git.

## 2. Integração com o modelo semântico Power BI
- Conectar ao modelo semântico existente usando o conector oficial suportado com **autenticação delegada** (usando a identidade do usuário logado).
- **Nunca duplicar cálculos DAX no frontend.** Sempre consultar as medidas definidas no modelo semântico (ver `MODEL_METADATA.md`).
- Usar exatamente os nomes de tabelas, colunas e medidas existentes em `MODEL_METADATA.md`.

## 3. Persistência de dados (PostgreSQL)
- Usar o **banco de dados PostgreSQL integrado** do Fabric App para persistir dados transacionais (planos de ação, comentários, aprovações, status, auditoria).
- Validar permissões antes de operações de escrita e registrar metadados básicos de auditoria (`created_at`, `updated_at`, `created_by` quando aplicável).

## 4. Compatibilidade obrigatória com Power BI Pro
Quando o modo de licença for **Power BI Pro** (sem capacidade Fabric dedicada ou trial):
- **SEMPRE** configurar explicitamente no `rayfin/rayfin.yml` ao ativar o banco de dados:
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
- **NÃO** utilizar Rayfin Functions (`services.functions.enabled: false`).
- **NÃO** utilizar File Storage (`services.storage.enabled: false`).
- **NÃO** habilitar acesso anônimo.
- **NÃO** depender de recursos exclusivos de capacidades F/P ou Fabric Trial.

## 5. Scripts e ambiente Windows
- Todos os scripts PowerShell (`.ps1`) devem ser salvos em **UTF-8 com BOM** para evitar erros de parsing e acentuação no Windows PowerShell 5.1.

## 6. Qualidade e segurança
- Priorizar simplicidade, manutenibilidade e previsibilidade ponta a ponta.
- Não incluir credenciais, segredos, e-mails reais de clientes, modelos semânticos de clientes (`.pbip`, `.pbit`, `.pbix`, `.abf`) ou IDs sensíveis em repositórios de template versionados.
