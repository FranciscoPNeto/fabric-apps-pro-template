# Design System Padrão — Fabric Apps

Diretrizes visuais para manter consistência entre todos os aplicativos criados a partir do template.

## Paleta de cores
- **Tema:** Light-first, minimalista e contemporâneo (estilo enterprise).
- **Fundo da página:** `#F6F7F5`
- **Superfície de cards:** `#FFFFFF`
- **Cor primária (accent):** `#185B50`
- **Texto principal:** `#172D27`
- **Texto secundário:** `#52665E`
- **Indicador positivo / meta atingida:** Verde (`#185B50` ou equivalente de alto contraste)
- **Indicador de atenção / abaixo da meta:** Âmbar (`#B45309` / `#D97706`) ou vermelho semântico (`#B42318`) quando crítico

## Tipografia e layout
- Fonte sans-serif limpa e legível (ex.: Inter, Segoe UI, system-ui).
- Espaçamento generoso (whitespace) e bordas sutis (`1px solid` suave).
- Evitar gradientes excessivos, sombras pesadas, animações chamativas e elementos puramente decorativos.
- Priorizar alinhamento tabular (`font-variant-numeric: tabular-nums`) em tabelas, KPIs e valores monetários.

## Idioma e formatação
- Todo texto visível ao usuário deve estar em **português do Brasil (`pt-BR`)**.
- Valores monetários em BRL (`R$ 1.234,56`) e percentuais com vírgula decimal (`94,5%`), respeitando as máscaras definidas em `MODEL_METADATA.md`.
- Datas no padrão brasileiro (`dd/MM/aaaa`) ou competência legível (`novembro de 2026`).
