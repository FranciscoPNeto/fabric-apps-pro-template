#!/usr/bin/env python3
"""
Gerador de Fabric App padrão (genérico) a partir de model-metadata.json e app-config.json.

Uso:
    python scripts/generate_generic_app.py
    python scripts/generate_generic_app.py --project-dir caminho/para/app
    python scripts/generate_generic_app.py --force

Gera dentro de app/:
    - index.html
    - styles.css
    - app.js
    - data/model-config.json
    - data/model-config.js
    - sql/schema.sql
    - README.md
"""

from __future__ import annotations

import argparse
import json
import random
import re
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from rayfin_templates import (  # noqa: E402
    build_rayfin_app_css,
    build_rayfin_app_tsx,
    build_rayfin_data_entity_ts,
    build_rayfin_data_index_ts,
    build_rayfin_dax_ts,
    build_rayfin_empty_data_index_ts,
    build_rayfin_empty_shared_index_ts,
    build_rayfin_shared_index_ts,
)


SAMPLE_LOJAS = [
    ("Loja Centro SP", "SP", "Grande"),
    ("Loja Campinas", "SP", "Médio"),
    ("Loja Curitiba Batel", "PR", "Grande"),
    ("Loja Porto Alegre", "RS", "Médio"),
    ("Loja Belo Horizonte", "MG", "Grande"),
    ("Loja Florianópolis", "SC", "Pequeno"),
    ("Loja Goiânia", "GO", "Médio"),
    ("Loja Salvador", "BA", "Grande"),
    ("Loja Recife Boa Viagem", "PE", "Médio"),
    ("Loja Brasília Asa Sul", "DF", "Grande"),
    ("Loja Fortaleza", "CE", "Médio"),
    ("Loja Ribeirão Preto", "SP", "Pequeno"),
]

SAMPLE_PRODUTOS = [
    ("Cimento CP-II 50kg", "Básicos", "Votoran", 38.90, 27.50),
    ("Tijolo Cerâmico 8 Furos", "Alvenaria", "Cerâmica Sul", 1.15, 0.72),
    ("Tinta Acrílica Fosca 18L", "Pintura", "Suvinil", 329.00, 224.00),
    ("Porcelanato Acet. 60x60", "Revestimentos", "Portobello", 89.90, 58.40),
    ("Argamassa AC-III 20kg", "Argamassas", "Quartzolit", 42.50, 26.80),
    ("Tubo PVC Esgoto 100mm", "Hidráulica", "Tigre", 64.90, 41.20),
    ("Cabo Flexível 2,5mm 100m", "Elétrica", "Prysmian", 189.00, 128.00),
    ("Torneira Gourmet Inox", "Metais", "Deca", 259.00, 169.50),
    ("Telha Fibrocimento 2,44m", "Cobertura", "Brasilit", 54.90, 36.10),
    ("Fechadura Externa Roseta", "Ferragens", "Pado", 118.00, 72.30),
    ("Rejunte Flexível 5kg", "Revestimentos", "Quartzolit", 34.90, 20.10),
    ("Disjuntor DIN Bipolar 32A", "Elétrica", "Schneider", 47.50, 29.80),
]

SAMPLE_CLIENTES = [
    ("Construtora Horizonte Ltda", "PJ", "SP"),
    ("Engenharia Alfa S/A", "PJ", "MG"),
    ("Carlos Eduardo Mendes", "PF", "PR"),
    ("Obra Prima Reformas", "PJ", "SC"),
    ("Mariana Costa Silva", "PF", "RS"),
    ("Vértice Incorporadora", "PJ", "SP"),
    ("João Pedro Oliveira", "PF", "BA"),
    ("Norte Sul Construções", "PJ", "GO"),
    ("Ana Beatriz Santos", "PF", "DF"),
    ("Studio Casa Moderna", "PJ", "PE"),
    ("Rafael Almeida Rocha", "PF", "CE"),
    ("Prime Edificações Ltda", "PJ", "SP"),
]

SAMPLE_FORNECEDORES = [
    ("Votorantim Cimentos", "SP"),
    ("Tigre Tubos e Conexões", "SC"),
    ("Suvinil Tintas Brasil", "SP"),
    ("Portobello Revestimentos", "SC"),
    ("Weber Quartzolit", "SP"),
    ("Deca Metais Sanitários", "SP"),
    ("Prysmian Cabos", "SP"),
    ("Brasilit Coberturas", "PR"),
    ("Pado Ferragens", "PR"),
    ("Schneider Electric", "SP"),
    ("Cerâmica Sul Indústria", "RS"),
    ("Amanco Wavin Brasil", "SC"),
]

SAMPLE_UFS = ["SP", "MG", "PR", "SC", "RS", "GO", "BA", "PE", "DF", "CE"]
SAMPLE_CANAIS = ["Loja Física", "E-commerce", "Televendas", "B2B Direto"]
SAMPLE_PAGAMENTOS = ["PIX", "Cartão de Crédito", "Boleto 30d", "Cartão de Débito"]
SAMPLE_ESTOQUE_STATUS = ["Normal", "Atenção", "Crítico", "Normal", "Crítico"]
SAMPLE_STATUS = ["Ativo", "Em análise", "Concluído", "Pendente"]


def is_hidden_auto_table(table: dict[str, Any]) -> bool:
    name = str(table.get("name", ""))
    if table.get("isHidden") is True:
        return True
    if name.startswith("LocalDateTable_") or name.startswith("DateTableTemplate_"):
        return True
    return False


def classify_table(table: dict[str, Any], relationships: list[dict[str, Any]]) -> str:
    name_low = str(table.get("name", "")).lower()
    if name_low.startswith(("fato", "fact", "ft_")):
        return "fato"
    if name_low.startswith(("dim", "d_")):
        return "dimensao"
    tname = table.get("name", "")
    is_from = any(r.get("fromTable") == tname for r in relationships)
    is_to = any(r.get("toTable") == tname for r in relationships)
    if is_from and not is_to:
        return "fato"
    if is_to and not is_from:
        return "dimensao"
    numeric_non_keys = [
        c for c in table.get("columns", [])
        if str(c.get("dataType", "")).lower() in ("int64", "double", "decimal", "currency")
        and not str(c.get("name", "")).lower().startswith("id")
        and not str(c.get("name", "")).lower().endswith("_id")
    ]
    return "fato" if len(numeric_non_keys) >= 2 else "dimensao"


def infer_format_kind(col_name: str, data_type: str) -> str:
    nl = col_name.lower()
    dt = data_type.lower()
    if dt in ("datetime", "date") or nl.startswith("data") or nl in ("ano_mes",):
        return "date"
    if dt == "boolean":
        return "boolean"
    if dt in ("int64", "double", "decimal", "currency"):
        if any(k in nl for k in ("percentual", "margem", "atingimento", "taxa", "desconto_pct", "pct")):
            return "percent"
        if any(k in nl for k in ("valor", "preco", "custo", "lucro", "meta_faturamento", "faturamento", "receita", "ticket", "amount", "revenue", "target")):
            return "currency"
        if nl.startswith("id_") or nl == "id" or nl.endswith("key") or nl in ("ano", "mes", "dia", "trimestre", "dia_semana"):
            return "id"
        return "number"
    return "text"


def parse_prompt_fallback(prompt_path: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    if not prompt_path.exists():
        return result
    content = prompt_path.read_text(encoding="utf-8-sig")
    patterns = {
        "appName": r"\*\*Nome do app:\*\*\s*`([^`]+)`",
        "workspaceName": r"\*\*Workspace Power BI[^:]*:\*\*\s*`([^`]+)`",
        "semanticModelName": r"\*\*Modelo sem[âa]ntico:\*\*\s*`([^`]+)`",
        "licenseMode": r"\*\*Modo de licen[çc]a:\*\*\s*`([^`]+)`",
    }
    for key, pat in patterns.items():
        m = re.search(pat, content, flags=re.IGNORECASE)
        if m:
            result[key] = m.group(1).strip()
    return result


def load_app_config(project_dir: Path, metadata: dict[str, Any]) -> dict[str, str]:
    cfg_path = project_dir / "app-config.json"
    cfg: dict[str, Any] = {}
    if cfg_path.exists():
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
        except Exception:
            cfg = {}
    prompt_cfg = parse_prompt_fallback(project_dir / "PROMPT.md")
    app_name = str(cfg.get("appName") or prompt_cfg.get("appName") or project_dir.name)
    workspace_name = str(cfg.get("workspaceName") or prompt_cfg.get("workspaceName") or app_name)
    model_name = str(cfg.get("semanticModelName") or prompt_cfg.get("semanticModelName") or metadata.get("modelName") or app_name)
    license_mode = str(cfg.get("licenseMode") or prompt_cfg.get("licenseMode") or "Power BI Pro")
    return {
        "appName": app_name,
        "workspaceName": workspace_name,
        "semanticModelName": model_name,
        "licenseMode": license_mode,
        "culture": str(metadata.get("culture") or "pt-BR"),
        "sourceFormat": str(metadata.get("sourceFormat") or "PBIP / PBIT"),
    }


def generate_preview_rows(
    table_name: str,
    columns: list[dict[str, Any]],
    rng: random.Random,
    row_count: int = 12,
) -> list[dict[str, Any]]:
    t_low = table_name.lower()
    rows: list[dict[str, Any]] = []
    base_date = date(2026, 11, 1)

    for i in range(row_count):
        row: dict[str, Any] = {}
        d_val = base_date - timedelta(days=(row_count - 1 - i) * 3)
        loja_info = SAMPLE_LOJAS[i % len(SAMPLE_LOJAS)]
        prod_info = SAMPLE_PRODUTOS[i % len(SAMPLE_PRODUTOS)]
        cli_info = SAMPLE_CLIENTES[i % len(SAMPLE_CLIENTES)]
        forn_info = SAMPLE_FORNECEDORES[i % len(SAMPLE_FORNECEDORES)]

        # Pre-compute coherent sales figures per row
        qty = rng.randint(4, 48)
        unit_price = prod_info[3]
        unit_cost = prod_info[4]
        disc_pct = rng.choice([0, 2, 5, 8, 10])
        gross = round(qty * unit_price, 2)
        disc_val = round(gross * disc_pct / 100.0, 2)
        net = round(gross - disc_val, 2)
        cost_total = round(qty * unit_cost, 2)
        profit = round(net - cost_total, 2)

        stock_qty = rng.randint(8, 220)
        stock_min = rng.randint(20, 80)
        stock_status = "Crítico" if stock_qty < stock_min * 0.6 else ("Atenção" if stock_qty < stock_min else "Normal")

        for col in columns:
            cname = str(col.get("name", ""))
            cl = cname.lower()
            dt = str(col.get("dataType", "string")).lower()

            val: Any
            if cl == "id_data" or cl == "datekey":
                val = int(d_val.strftime("%Y%m%d"))
            elif cl == "id_loja":
                val = (i % len(SAMPLE_LOJAS)) + 1 if "dim_loja" in t_low else rng.randint(1, len(SAMPLE_LOJAS))
            elif cl == "id_produto":
                val = (i % len(SAMPLE_PRODUTOS)) + 1 if "dim_produto" in t_low else rng.randint(1, len(SAMPLE_PRODUTOS))
            elif cl == "id_cliente":
                val = (i % len(SAMPLE_CLIENTES)) + 1 if "dim_cliente" in t_low else rng.randint(1, len(SAMPLE_CLIENTES))
            elif cl == "id_fornecedor":
                val = (i % len(SAMPLE_FORNECEDORES)) + 1 if "dim_fornecedor" in t_low else rng.randint(1, len(SAMPLE_FORNECEDORES))
            elif cl.startswith("id_") or cl == "id" or cl.endswith("_id"):
                val = 1001 + i if ("venda" in t_low or "fact" in t_low or "fato" in t_low) else i + 1
            elif dt in ("datetime", "date"):
                val = d_val.isoformat()
            elif cl == "ano":
                val = d_val.year
            elif cl == "mes":
                val = d_val.month
            elif cl == "dia":
                val = d_val.day
            elif cl == "trimestre":
                val = ((d_val.month - 1) // 3) + 1
            elif cl == "dia_semana":
                val = d_val.isoweekday()
            elif cl == "nome_loja":
                val = loja_info[0]
            elif cl == "porte":
                val = loja_info[2]
            elif cl == "nome_produto":
                val = prod_info[0]
            elif cl == "categoria":
                val = prod_info[1]
            elif cl == "marca":
                val = prod_info[2]
            elif cl == "nome_cliente":
                val = cli_info[0]
            elif cl == "tipo_cliente":
                val = cli_info[1]
            elif cl == "nome_fornecedor":
                val = forn_info[0]
            elif cl == "uf":
                if "loja" in t_low:
                    val = loja_info[1]
                elif "cliente" in t_low:
                    val = cli_info[2]
                elif "fornecedor" in t_low:
                    val = forn_info[1]
                else:
                    val = SAMPLE_UFS[i % len(SAMPLE_UFS)]
            elif cl == "canal":
                val = SAMPLE_CANAIS[rng.randint(0, len(SAMPLE_CANAIS) - 1)]
            elif cl == "forma_pagamento":
                val = SAMPLE_PAGAMENTOS[rng.randint(0, len(SAMPLE_PAGAMENTOS) - 1)]
            elif "situacao" in cl:
                val = stock_status
            elif cl == "status":
                val = SAMPLE_STATUS[i % len(SAMPLE_STATUS)]
            elif cl == "quantidade_estoque":
                val = stock_qty
            elif cl == "estoque_minimo":
                val = stock_min
            elif cl == "valor_estoque":
                val = round(stock_qty * unit_cost, 2) if dt in ("double", "decimal", "currency") else int(round(stock_qty * unit_cost))
            elif cl == "quantidade":
                val = qty
            elif cl == "preco_venda":
                val = unit_price if dt in ("double", "decimal", "currency") else int(round(unit_price))
            elif cl == "custo_unitario":
                val = unit_cost if dt in ("double", "decimal", "currency") else int(round(unit_cost))
            elif cl == "percentual_desconto":
                val = disc_pct
            elif cl == "valor_bruto":
                val = gross if dt in ("double", "decimal", "currency") else int(round(gross))
            elif cl == "valor_desconto":
                val = disc_val if dt in ("double", "decimal", "currency") else int(round(disc_val))
            elif cl == "valor_liquido":
                val = net if dt in ("double", "decimal", "currency") else int(round(net))
            elif cl == "custo_total":
                val = cost_total if dt in ("double", "decimal", "currency") else int(round(cost_total))
            elif cl == "lucro_bruto":
                val = profit if dt in ("double", "decimal", "currency") else int(round(profit))
            elif cl == "meta_faturamento":
                val = rng.randint(45000, 165000)
            elif cl == "meta_margem_percentual":
                val = rng.randint(22, 38)
            elif dt == "boolean":
                val = bool(i % 2 == 0)
            elif dt == "int64":
                if any(k in cl for k in ("valor", "faturamento", "meta", "receita", "custo", "lucro", "preco")):
                    val = rng.randint(150, 15000)
                elif any(k in cl for k in ("percentual", "margem", "taxa", "pct")):
                    val = rng.randint(5, 95)
                else:
                    val = rng.randint(1, 200)
            elif dt in ("double", "decimal", "currency"):
                if any(k in cl for k in ("percentual", "margem", "taxa", "pct")):
                    val = round(rng.uniform(5.0, 95.0), 2)
                else:
                    val = round(rng.uniform(25.0, 9800.0), 2)
            else:
                val = f"{cname.replace('_', ' ').title()} {i + 1:02d}"

            row[cname] = val
        rows.append(row)
    return rows


def build_kpis(
    visible_tables: list[dict[str, Any]],
    measures: list[dict[str, Any]],
    preview_rows: dict[str, list[dict[str, Any]]],
    rng: random.Random,
) -> list[dict[str, Any]]:
    kpis: list[dict[str, Any]] = []

    if measures:
        for m in measures[:4]:
            m_name = str(m.get("name", "Medida"))
            m_fmt = str(m.get("formatString") or "")
            low = m_name.lower()
            if "%" in m_fmt or "percent" in low or "ating" in low or "margem" in low or "pct" in low:
                kind = "percent"
                val = round(rng.uniform(78.0, 118.0), 1)
            elif "r$" in m_fmt.lower() or "c" in m_fmt.lower()[:1] or any(
                k in low for k in ("valor", "receita", "faturamento", "meta", "revenue", "target", "gap", "lucro", "venda", "custo")
            ):
                kind = "currency"
                val = round(rng.uniform(45000.0, 950000.0), 2)
            else:
                kind = "number"
                val = rng.randint(120, 4800)

            kpis.append({
                "label": m_name,
                "value": val,
                "formatKind": kind,
                "source": f"Medida DAX · {m.get('table', '')}",
                "dax": str(m.get("expression") or f"[{m_name}]"),
                "isMeasure": True,
                "note": "Prévia local — conectar ao modelo semântico para valor real",
            })
        return kpis

    # No DAX measures: auto-select up to 4 prominent numeric columns from fact tables
    priority_keywords = [
        ("valor_liquido", "SUM", "Faturamento Líquido"),
        ("meta_faturamento", "SUM", "Meta de Faturamento"),
        ("lucro_bruto", "SUM", "Lucro Bruto"),
        ("valor_estoque", "SUM", "Valor em Estoque"),
        ("valor_bruto", "SUM", "Faturamento Bruto"),
        ("quantidade_estoque", "SUM", "Qtd. em Estoque"),
        ("quantidade", "SUM", "Quantidade Total"),
        ("meta_margem_percentual", "AVERAGE", "Meta de Margem (%)"),
        ("custo_total", "SUM", "Custo Total"),
    ]

    fact_tables = [t for t in visible_tables if t["tableRole"] == "fato"]
    candidates: list[tuple[int, dict[str, Any], dict[str, Any], str, str]] = []

    for t in fact_tables:
        tname = t["name"]
        for c in t["columns"]:
            cname = c["name"]
            cl = cname.lower()
            dt = str(c.get("dataType", "")).lower()
            if dt not in ("int64", "double", "decimal", "currency"):
                continue
            if cl.startswith("id_") or cl == "id" or cl.endswith("_id") or cl.endswith("key"):
                continue
            matched = False
            for idx, (kw, agg, pretty) in enumerate(priority_keywords):
                if kw == cl or kw in cl:
                    candidates.append((idx, t, c, agg, pretty))
                    matched = True
                    break
            if not matched:
                agg = "AVERAGE" if c.get("formatKind") == "percent" else "SUM"
                pretty = cname.replace("_", " ").title()
                candidates.append((99, t, c, agg, pretty))

    candidates.sort(key=lambda x: x[0])
    seen_labels: set[str] = set()

    for _, t, c, agg, pretty in candidates:
        if len(kpis) >= 4:
            break
        if pretty in seen_labels:
            continue
        seen_labels.add(pretty)
        tname = t["name"]
        cname = c["name"]
        rows = preview_rows.get(tname, [])
        nums = [float(r[cname]) for r in rows if isinstance(r.get(cname), (int, float))]
        if agg == "AVERAGE" and nums:
            val = round(sum(nums) / len(nums), 2)
        else:
            val = round(sum(nums), 2)
        kpis.append({
            "label": pretty,
            "value": val,
            "formatKind": c.get("formatKind", "number"),
            "source": f"{tname}[{cname}]",
            "dax": f"{agg}('{tname}'[{cname}])",
            "isMeasure": False,
            "note": "Sugestão de medida DAX (modelo sem medidas definidas)",
        })

    # Pad with model structural KPIs if fewer than 4 numeric columns exist
    if len(kpis) < 4:
        kpis.append({
            "label": "Tabelas de Negócio",
            "value": len(visible_tables),
            "formatKind": "number",
            "source": "Metadados do modelo",
            "dax": "Tabelas visíveis",
            "isMeasure": False,
            "note": "Extraído de model-metadata.json",
        })
    return kpis[:4]


def build_styles_css() -> str:
    return """/* Design System Padrão — Fabric Apps (Light-first + Dark mode) */

:root {
  --bg: #F6F7F5;
  --surface: #FFFFFF;
  --surface-muted: #EFF2F0;
  --surface-hover: #E9EFEC;
  --border: #DCE3DF;
  --accent: #185B50;
  --accent-hover: #134A41;
  --accent-soft: #E6F2EF;
  --text: #172D27;
  --text-secondary: #52665E;
  --warning: #B45309;
  --warning-soft: #FEF3C7;
  --danger: #B42318;
  --danger-soft: #FEE4E2;
  --success: #185B50;
  --success-soft: #E6F2EF;
  --info-soft: #E8F0F2;
  --shadow-sm: 0 1px 2px rgba(23, 45, 39, 0.05);
  --shadow-md: 0 4px 12px rgba(23, 45, 39, 0.07);
  --radius-sm: 8px;
  --radius-md: 12px;
  --radius-lg: 16px;
}

[data-theme="dark"] {
  --bg: #0E1513;
  --surface: #15201D;
  --surface-muted: #1B2925;
  --surface-hover: #21322D;
  --border: #273A35;
  --accent: #2EA893;
  --accent-hover: #3BC0A8;
  --accent-soft: rgba(46, 168, 147, 0.16);
  --text: #E7F0EC;
  --text-secondary: #98AEA6;
  --warning: #F59E0B;
  --warning-soft: rgba(245, 158, 11, 0.16);
  --danger: #F87171;
  --danger-soft: rgba(248, 113, 113, 0.16);
  --success: #34D399;
  --success-soft: rgba(52, 211, 153, 0.16);
  --info-soft: rgba(46, 168, 147, 0.12);
  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.28);
  --shadow-md: 0 6px 18px rgba(0, 0, 0, 0.32);
}

*, *::before, *::after {
  box-sizing: border-box;
}

html, body {
  margin: 0;
  padding: 0;
  background-color: var(--bg);
  color: var(--text);
  font-family: Inter, "Segoe UI", system-ui, -apple-system, BlinkMacSystemFont, sans-serif;
  font-size: 14px;
  line-height: 1.5;
  -webkit-font-smoothing: antialiased;
  transition: background-color 0.2s ease, color 0.2s ease;
}

.app-shell {
  max-width: 1360px;
  margin: 0 auto;
  padding: 20px 24px 48px;
}

/* Header */
.app-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  padding-bottom: 18px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 18px;
}

.brand-block {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.title-row {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.brand-mark {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  background: var(--accent);
  color: #FFFFFF;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 14px;
  letter-spacing: 0.02em;
  flex-shrink: 0;
}

.app-title {
  margin: 0;
  font-size: 22px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--text);
}

.meta-badges {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 3px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 500;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text-secondary);
}

.badge-accent {
  background: var(--accent-soft);
  border-color: transparent;
  color: var(--accent);
}

.badge-fact {
  background: var(--accent-soft);
  border-color: transparent;
  color: var(--accent);
}

.badge-dim {
  background: var(--surface-muted);
  border-color: var(--border);
  color: var(--text-secondary);
}

.badge-warning {
  background: var(--warning-soft);
  border-color: transparent;
  color: var(--warning);
}

.badge-danger {
  background: var(--danger-soft);
  border-color: transparent;
  color: var(--danger);
}

.badge-success {
  background: var(--success-soft);
  border-color: transparent;
  color: var(--success);
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

/* Buttons */
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  height: 36px;
  padding: 0 14px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text);
  font-family: inherit;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: background-color 0.15s ease, border-color 0.15s ease, color 0.15s ease;
  white-space: nowrap;
}

.btn:hover {
  background: var(--surface-hover);
}

.btn-primary {
  background: var(--accent);
  border-color: var(--accent);
  color: #FFFFFF;
}

.btn-primary:hover {
  background: var(--accent-hover);
  border-color: var(--accent-hover);
}

[data-theme="dark"] .btn-primary {
  color: #081512;
  font-weight: 600;
}

.btn-ghost {
  background: transparent;
  border-color: transparent;
  color: var(--text-secondary);
}

.btn-ghost:hover {
  background: var(--surface-muted);
  color: var(--text);
}

.btn-sm {
  height: 30px;
  padding: 0 10px;
  font-size: 12px;
}

.btn-danger-ghost {
  background: transparent;
  border-color: transparent;
  color: var(--danger);
}

.btn-danger-ghost:hover {
  background: var(--danger-soft);
}

/* Preview Banner */
.notice-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 11px 16px;
  margin-bottom: 20px;
  border-radius: var(--radius-md);
  background: var(--info-soft);
  border: 1px solid var(--border);
  color: var(--text-secondary);
  font-size: 12.5px;
}

.notice-banner strong {
  color: var(--text);
}

/* Tabs */
.tab-bar {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 4px;
  background: var(--surface-muted);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  margin-bottom: 22px;
  width: fit-content;
  max-width: 100%;
  overflow-x: auto;
}

.tab-btn {
  border: none;
  background: transparent;
  color: var(--text-secondary);
  font-family: inherit;
  font-size: 13px;
  font-weight: 500;
  padding: 8px 16px;
  border-radius: var(--radius-sm);
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  white-space: nowrap;
  transition: background-color 0.15s ease, color 0.15s ease;
}

.tab-btn:hover {
  color: var(--text);
}

.tab-btn.active {
  background: var(--surface);
  color: var(--accent);
  font-weight: 600;
  box-shadow: var(--shadow-sm);
}

.tab-count {
  font-size: 11px;
  padding: 1px 6px;
  border-radius: 999px;
  background: var(--surface-muted);
  color: var(--text-secondary);
  font-variant-numeric: tabular-nums;
}

.tab-btn.active .tab-count {
  background: var(--accent-soft);
  color: var(--accent);
}

.tab-panel {
  display: none;
}

.tab-panel.active {
  display: block;
}

/* KPI Grid */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 20px;
}

@media (max-width: 1024px) {
  .kpi-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 560px) {
  .kpi-grid {
    grid-template-columns: 1fr;
  }
}

.kpi-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 18px 20px;
  box-shadow: var(--shadow-sm);
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.kpi-label {
  font-size: 12.5px;
  font-weight: 600;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.03em;
}

.kpi-value {
  font-size: 26px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--text);
  font-variant-numeric: tabular-nums;
  line-height: 1.2;
}

.kpi-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  font-size: 11.5px;
  color: var(--text-secondary);
  margin-top: 2px;
}

.kpi-dax {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 11px;
  background: var(--surface-muted);
  padding: 2px 6px;
  border-radius: 5px;
  color: var(--text-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 100%;
}

/* Cards */
.card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-sm);
  overflow: hidden;
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  padding: 16px 20px;
  border-bottom: 1px solid var(--border);
}

.card-title {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  color: var(--text);
}

.card-subtitle {
  margin: 2px 0 0;
  font-size: 12.5px;
  color: var(--text-secondary);
}

.card-body {
  padding: 16px 20px;
}

/* Toolbar & Inputs */
.toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.input, .select, .textarea {
  height: 36px;
  padding: 0 12px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text);
  font-family: inherit;
  font-size: 13px;
  outline: none;
  transition: border-color 0.15s ease;
}

.input:focus, .select:focus, .textarea:focus {
  border-color: var(--accent);
}

.input-search {
  min-width: 220px;
}

.textarea {
  height: auto;
  min-height: 76px;
  padding: 10px 12px;
  resize: vertical;
}

/* Table pills & column selector */
.table-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 14px 20px;
  border-bottom: 1px solid var(--border);
  background: var(--surface-muted);
}

.table-pill {
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text-secondary);
  font-family: inherit;
  font-size: 12.5px;
  font-weight: 500;
  padding: 6px 12px;
  border-radius: 999px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  transition: all 0.15s ease;
}

.table-pill:hover {
  border-color: var(--accent);
  color: var(--text);
}

.table-pill.active {
  background: var(--accent);
  border-color: var(--accent);
  color: #FFFFFF;
}

[data-theme="dark"] .table-pill.active {
  color: #081512;
  font-weight: 600;
}

.pill-role {
  font-size: 10px;
  text-transform: uppercase;
  opacity: 0.78;
}

.column-picker {
  padding: 12px 20px;
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.column-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  flex: 1;
}

.col-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 6px;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text-secondary);
  font-size: 12px;
  cursor: pointer;
  user-select: none;
  transition: all 0.15s ease;
}

.col-chip input {
  accent-color: var(--accent);
  margin: 0;
  cursor: pointer;
}

.col-chip.checked {
  background: var(--accent-soft);
  border-color: transparent;
  color: var(--text);
}

.column-picker-actions {
  display: flex;
  gap: 6px;
  flex-shrink: 0;
}

/* Data Table */
.table-wrap {
  width: 100%;
  overflow-x: auto;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}

.data-table th {
  text-align: left;
  padding: 11px 14px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
  background: var(--surface-muted);
  border-bottom: 1px solid var(--border);
  white-space: nowrap;
  user-select: none;
}

.data-table th.sortable {
  cursor: pointer;
}

.data-table th.sortable:hover {
  color: var(--text);
}

.data-table th.num,
.data-table td.num {
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.data-table td {
  padding: 10px 14px;
  border-bottom: 1px solid var(--border);
  color: var(--text);
  white-space: nowrap;
}

.data-table tbody tr:hover {
  background: var(--surface-hover);
}

.data-table tbody tr:last-child td {
  border-bottom: none;
}

.sort-indicator {
  margin-left: 5px;
  font-size: 10px;
  opacity: 0.65;
}

.empty-state {
  padding: 36px 20px;
  text-align: center;
  color: var(--text-secondary);
}

/* Pagination */
.table-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  padding: 12px 20px;
  border-top: 1px solid var(--border);
  background: var(--surface);
  font-size: 12.5px;
  color: var(--text-secondary);
}

.pagination-controls {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* Forms */
.form-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 14px;
}

@media (max-width: 820px) {
  .form-grid {
    grid-template-columns: 1fr;
  }
}

.form-field {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.form-field.span-2 {
  grid-column: span 2;
}

.form-field.span-3 {
  grid-column: span 3;
}

@media (max-width: 820px) {
  .form-field.span-2,
  .form-field.span-3 {
    grid-column: span 1;
  }
}

.form-label {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
}

.form-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 10px;
  margin-top: 16px;
}

/* Model Structure Grid */
.structure-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 20px;
}

@media (max-width: 900px) {
  .structure-grid {
    grid-template-columns: 1fr;
  }
}

.col-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.col-tag {
  font-size: 11.5px;
  padding: 3px 8px;
  border-radius: 6px;
  background: var(--surface-muted);
  border: 1px solid var(--border);
  color: var(--text);
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}

.col-tag span {
  color: var(--text-secondary);
  margin-left: 4px;
  font-family: inherit;
  font-size: 10.5px;
}

.code-inline {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 12px;
  background: var(--surface-muted);
  padding: 2px 6px;
  border-radius: 5px;
}

/* Footer */
.app-footer {
  margin-top: 28px;
  padding-top: 16px;
  border-top: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  font-size: 12px;
  color: var(--text-secondary);
}

.toast {
  position: fixed;
  right: 24px;
  bottom: 24px;
  padding: 10px 16px;
  border-radius: var(--radius-sm);
  background: var(--text);
  color: var(--surface);
  font-size: 13px;
  font-weight: 500;
  box-shadow: var(--shadow-md);
  opacity: 0;
  transform: translateY(10px);
  pointer-events: none;
  transition: opacity 0.2s ease, transform 0.2s ease;
  z-index: 50;
}

.toast.show {
  opacity: 1;
  transform: translateY(0);
}
"""


def build_index_html(app_name: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{app_name} — Fabric App Padrão</title>
  <link rel="stylesheet" href="./styles.css" />
</head>
<body>
  <div class="app-shell">
    <header class="app-header">
      <div class="brand-block">
        <div class="title-row">
          <div class="brand-mark" aria-hidden="true">FA</div>
          <h1 class="app-title" id="appTitle">{app_name}</h1>
          <span class="badge badge-accent" id="licenseBadge">Power BI Pro</span>
        </div>
        <div class="meta-badges">
          <span class="badge" id="workspaceBadge">Workspace: —</span>
          <span class="badge" id="modelBadge">Modelo: —</span>
          <span class="badge" id="formatBadge">Formato: —</span>
        </div>
      </div>

      <div class="header-actions">
        <button class="btn" id="btnExportCsv" type="button" title="Exportar tabela atual para CSV">
          Exportar CSV
        </button>
        <button class="btn" id="btnThemeToggle" type="button" aria-label="Alternar tema claro e escuro">
          Modo Escuro
        </button>
      </div>
    </header>

    <div class="notice-banner" role="status">
      <div>
        <strong>MODO PREVIEW — DADOS SIMULADOS (apenas visualização local).</strong>
        Estes valores <strong>não</strong> vêm do Power BI e servem somente para validar layout, colunas e filtros.
        O aplicativo de <strong>Produção</strong> (em <code>rayfin-app/</code>) consulta exclusivamente dados reais via conector <code>fabric-semanticmodel</code> com autenticação delegada.
      </div>
      <span class="badge badge-warning">Preview · Simulado</span>
    </div>

    <nav class="tab-bar" role="tablist" aria-label="Seções do aplicativo">
      <button class="tab-btn active" role="tab" aria-selected="true" data-tab="analytics" type="button">
        Visão Analítica
      </button>
      <button class="tab-btn" role="tab" aria-selected="false" data-tab="structure" type="button">
        Estrutura do Modelo <span class="tab-count" id="tabTablesCount">0</span>
      </button>
      <button class="tab-btn" role="tab" aria-selected="false" data-tab="actions" type="button">
        Gestão de Ações <span class="tab-count" id="tabActionsCount">0</span>
      </button>
    </nav>

    <!-- ABA 1: VISÃO ANALÍTICA -->
    <section id="tab-analytics" class="tab-panel active" role="tabpanel">
      <div class="kpi-grid" id="kpiGrid"></div>

      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title" id="selectedTableTitle">Explorador de Tabelas</h2>
            <p class="card-subtitle" id="selectedTableSubtitle">Selecione uma tabela, escolha as colunas visíveis e filtre os registros.</p>
          </div>
          <div class="toolbar">
            <input
              type="search"
              id="tableSearch"
              class="input input-search"
              placeholder="Buscar em todas as colunas visíveis..."
              aria-label="Buscar registros na tabela"
            />
            <select id="pageSizeSelect" class="select" aria-label="Registros por página">
              <option value="10" selected>10 linhas</option>
              <option value="25">25 linhas</option>
              <option value="50">50 linhas</option>
            </select>
          </div>
        </div>

        <div class="table-pills" id="tablePills" aria-label="Tabelas disponíveis"></div>

        <div class="column-picker">
          <div class="column-chips" id="columnChips"></div>
          <div class="column-picker-actions">
            <button type="button" class="btn btn-sm" id="btnShowAllCols">Mostrar todas</button>
            <button type="button" class="btn btn-sm" id="btnCompactCols">Compactar</button>
          </div>
        </div>

        <div class="table-wrap">
          <table class="data-table" id="dataTable">
            <thead id="dataTableHead"></thead>
            <tbody id="dataTableBody"></tbody>
          </table>
        </div>

        <div class="table-footer">
          <span id="tableInfo">0 registros</span>
          <div class="pagination-controls">
            <button type="button" class="btn btn-sm" id="btnPrevPage">Anterior</button>
            <span id="pageIndicator">Página 1 de 1</span>
            <button type="button" class="btn btn-sm" id="btnNextPage">Próxima</button>
          </div>
        </div>
      </div>
    </section>

    <!-- ABA 2: ESTRUTURA DO MODELO -->
    <section id="tab-structure" class="tab-panel" role="tabpanel">
      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Medidas DAX</h2>
            <p class="card-subtitle">Indicadores definidos diretamente no modelo semântico do Power BI.</p>
          </div>
        </div>
        <div class="card-body" id="measuresContainer"></div>
      </div>

      <div class="structure-grid" id="tablesStructureGrid"></div>

      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Relacionamentos</h2>
            <p class="card-subtitle">Relacionamentos entre tabelas de negócio (excluindo tabelas automáticas de data ocultas).</p>
          </div>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Origem (N)</th>
                <th>Destino (1)</th>
                <th>Ativo</th>
                <th>Direção do filtro</th>
              </tr>
            </thead>
            <tbody id="relationshipsBody"></tbody>
          </table>
        </div>
      </div>
    </section>

    <!-- ABA 3: GESTÃO DE AÇÕES -->
    <section id="tab-actions" class="tab-panel" role="tabpanel">
      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Registrar Nova Ação</h2>
            <p class="card-subtitle">Persistência local em <code>localStorage</code> para testes — DDL pronto para PostgreSQL em <code>app/sql/schema.sql</code>.</p>
          </div>
        </div>
        <div class="card-body">
          <form id="actionForm">
            <div class="form-grid">
              <div class="form-field">
                <label class="form-label" for="actTable">Tabela / Entidade</label>
                <select id="actTable" class="select"></select>
              </div>
              <div class="form-field">
                <label class="form-label" for="actEntityLabel">Referência do registro</label>
                <input id="actEntityLabel" class="input" type="text" placeholder="Ex.: Loja Centro SP / ID 1001" required />
              </div>
              <div class="form-field">
                <label class="form-label" for="actOwner">Responsável</label>
                <input id="actOwner" class="input" type="text" placeholder="Ex.: Equipe Comercial" required />
              </div>
              <div class="form-field span-2">
                <label class="form-label" for="actTitle">Título da ação</label>
                <input id="actTitle" class="input" type="text" placeholder="Descreva brevemente o plano de ação" required />
              </div>
              <div class="form-field">
                <label class="form-label" for="actDueDate">Prazo</label>
                <input id="actDueDate" class="input" type="date" required />
              </div>
              <div class="form-field span-3">
                <label class="form-label" for="actDescription">Descrição detalhada</label>
                <textarea id="actDescription" class="textarea" placeholder="Contexto, meta esperada ou observações..."></textarea>
              </div>
            </div>
            <div class="form-actions">
              <button type="reset" class="btn">Limpar</button>
              <button type="submit" class="btn btn-primary">Salvar Ação</button>
            </div>
          </form>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <div>
            <h2 class="card-title">Ações Registradas</h2>
            <p class="card-subtitle">Atualize o status ou filtre as ações cadastradas.</p>
          </div>
          <div class="toolbar">
            <input type="search" id="actionSearch" class="input input-search" placeholder="Buscar ação, entidade ou responsável..." />
            <select id="actionStatusFilter" class="select" aria-label="Filtrar por status">
              <option value="Todos">Todos os status</option>
              <option value="Aberto">Aberto</option>
              <option value="Em andamento">Em andamento</option>
              <option value="Concluído">Concluído</option>
            </select>
          </div>
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Entidade</th>
                <th>Ação</th>
                <th>Responsável</th>
                <th>Prazo</th>
                <th>Status</th>
                <th>Ações</th>
              </tr>
            </thead>
            <tbody id="actionsTableBody"></tbody>
          </table>
        </div>
      </div>
    </section>

    <footer class="app-footer">
      <span id="footerMeta">Fabric App Padrão</span>
      <span>Compatível com tema Claro/Escuro • Zero dependências</span>
    </footer>
  </div>

  <div class="toast" id="toast" role="status" aria-live="polite"></div>

  <script src="./data/model-config.js"></script>
  <script src="./app.js"></script>
</body>
</html>
"""


def build_app_js() -> str:
    return """(function () {
  "use strict";

  const config = window.FABRIC_APP_CONFIG;
  if (!config) {
    document.body.innerHTML =
      '<div style="padding:32px;font-family:sans-serif">Erro: <code>data/model-config.js</code> não foi carregado.</div>';
    return;
  }

  const appMeta = config.app || {};
  const tables = Array.isArray(config.tables) ? config.tables : [];
  const measures = Array.isArray(config.measures) ? config.measures : [];
  const relationships = Array.isArray(config.relationships) ? config.relationships : [];
  const kpis = Array.isArray(config.kpis) ? config.kpis : [];
  const previewRows = config.previewRows || {};

  const THEME_KEY = "fabric_app_theme_" + (appMeta.appName || "default");
  const ACTIONS_KEY = "fabric_app_actions_" + (appMeta.appName || "default");

  const state = {
    theme: "light",
    activeTab: "analytics",
    selectedTableName: tables.length > 0 ? tables[0].name : null,
    visibleColumnsByTable: {},
    searchQuery: "",
    sortCol: null,
    sortDir: "asc",
    page: 1,
    pageSize: 10,
    actions: [],
    actionSearch: "",
    actionStatusFilter: "Todos",
  };

  // Inicializa colunas visíveis padrão (até 7 colunas por tabela para leitura limpa)
  tables.forEach((t) => {
    const cols = t.columns.map((c) => c.name);
    state.visibleColumnsByTable[t.name] = new Set(cols.slice(0, Math.min(7, cols.length)));
  });

  const numFmt = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 2 });
  const intFmt = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 0 });
  const curFmt = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
  const pctFmt = new Intl.NumberFormat("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });

  function escapeHtml(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function showToast(message) {
    const el = document.getElementById("toast");
    if (!el) return;
    el.textContent = message;
    el.classList.add("show");
    clearTimeout(showToast._timer);
    showToast._timer = setTimeout(() => el.classList.remove("show"), 2600);
  }

  function formatValue(val, formatKind) {
    if (val === null || val === undefined || val === "") return "—";
    if (formatKind === "currency" && typeof val === "number") return curFmt.format(val);
    if (formatKind === "percent" && typeof val === "number") return pctFmt.format(val) + "%";
    if (formatKind === "number" && typeof val === "number") {
      return Number.isInteger(val) ? intFmt.format(val) : numFmt.format(val);
    }
    if (formatKind === "id") return String(val);
    if (formatKind === "boolean") return val ? "Sim" : "Não";
    if (formatKind === "date" && typeof val === "string") {
      const m = val.match(/^(\\d{4})-(\\d{2})-(\\d{2})/);
      if (m) return `${m[3]}/${m[2]}/${m[1]}`;
    }
    return String(val);
  }

  function getSelectedTable() {
    return tables.find((t) => t.name === state.selectedTableName) || null;
  }

  function getVisibleColumns(table) {
    const set = state.visibleColumnsByTable[table.name] || new Set();
    return table.columns.filter((c) => set.has(c.name));
  }

  function getFilteredSortedRows(table) {
    const raw = previewRows[table.name] || [];
    const visCols = getVisibleColumns(table);
    const q = state.searchQuery.trim().toLowerCase();

    let filtered = raw;
    if (q) {
      filtered = raw.filter((row) =>
        visCols.some((c) => {
          const v = formatValue(row[c.name], c.formatKind).toLowerCase();
          const rawStr = String(row[c.name] ?? "").toLowerCase();
          return v.includes(q) || rawStr.includes(q);
        })
      );
    }

    if (state.sortCol) {
      const colName = state.sortCol;
      const dir = state.sortDir === "desc" ? -1 : 1;
      filtered = [...filtered].sort((a, b) => {
        const av = a[colName];
        const bv = b[colName];
        if (av === bv) return 0;
        if (av === null || av === undefined) return 1;
        if (bv === null || bv === undefined) return -1;
        if (typeof av === "number" && typeof bv === "number") return (av - bv) * dir;
        return String(av).localeCompare(String(bv), "pt-BR") * dir;
      });
    }

    return filtered;
  }

  // Tema Claro / Escuro
  function applyTheme(theme) {
    state.theme = theme === "dark" ? "dark" : "light";
    if (state.theme === "dark") {
      document.documentElement.setAttribute("data-theme", "dark");
    } else {
      document.documentElement.removeAttribute("data-theme");
    }
    const btn = document.getElementById("btnThemeToggle");
    if (btn) {
      btn.textContent = state.theme === "dark" ? "Modo Claro" : "Modo Escuro";
    }
    try {
      localStorage.setItem(THEME_KEY, state.theme);
    } catch (_) {}
  }

  function initTheme() {
    let saved = "light";
    try {
      saved = localStorage.getItem(THEME_KEY) || "light";
    } catch (_) {}
    applyTheme(saved);
  }

  // Persistência de ações (localStorage)
  function loadActions() {
    try {
      const raw = localStorage.getItem(ACTIONS_KEY);
      state.actions = raw ? JSON.parse(raw) : [];
      if (!Array.isArray(state.actions)) state.actions = [];
    } catch (_) {
      state.actions = [];
    }
  }

  function saveActions() {
    try {
      localStorage.setItem(ACTIONS_KEY, JSON.stringify(state.actions));
    } catch (_) {}
    const countEl = document.getElementById("tabActionsCount");
    if (countEl) countEl.textContent = String(state.actions.length);
  }

  // Header & Footer
  function renderChrome() {
    document.title = `${appMeta.appName || "Fabric App"} — Fabric App Padrão`;
    document.getElementById("appTitle").textContent = appMeta.appName || "Fabric App";
    document.getElementById("licenseBadge").textContent = appMeta.licenseMode || "Power BI Pro";
    document.getElementById("workspaceBadge").textContent = `Workspace: ${appMeta.workspaceName || "—"}`;
    document.getElementById("modelBadge").textContent = `Modelo: ${appMeta.semanticModelName || "—"}`;
    document.getElementById("formatBadge").textContent = `Origem: ${appMeta.sourceFormat || "PBIP/PBIT"}`;
    document.getElementById("tabTablesCount").textContent = String(tables.length);
    document.getElementById("tabActionsCount").textContent = String(state.actions.length);
    document.getElementById("footerMeta").textContent =
      `${appMeta.appName || "Fabric App"} • Gerado em ${config.generatedAt || "—"}`;
  }

  // KPIs
  function renderKpis() {
    const grid = document.getElementById("kpiGrid");
    if (!grid) return;
    if (kpis.length === 0) {
      grid.innerHTML = "";
      return;
    }
    grid.innerHTML = kpis
      .map(
        (k) => `
      <div class="kpi-card">
        <div class="kpi-label">${escapeHtml(k.label)}</div>
        <div class="kpi-value">${escapeHtml(formatValue(k.value, k.formatKind))}</div>
        <div class="kpi-meta">
          <span title="${escapeHtml(k.note || "")}">${escapeHtml(k.source || "")}</span>
        </div>
        <div class="kpi-dax" title="${escapeHtml(k.dax || "")}">${escapeHtml(k.dax || "")}</div>
      </div>`
      )
      .join("");
  }

  // Pills de tabelas
  function renderTablePills() {
    const container = document.getElementById("tablePills");
    if (!container) return;
    container.innerHTML = tables
      .map((t) => {
        const active = t.name === state.selectedTableName ? "active" : "";
        const roleLabel = t.tableRole === "fato" ? "Fato" : "Dim";
        return `
        <button type="button" class="table-pill ${active}" data-table="${escapeHtml(t.name)}">
          <span>${escapeHtml(t.name)}</span>
          <span class="pill-role">${roleLabel}</span>
        </button>`;
      })
      .join("");

    container.querySelectorAll(".table-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.selectedTableName = btn.getAttribute("data-table");
        state.sortCol = null;
        state.sortDir = "asc";
        state.page = 1;
        renderTablePills();
        renderColumnPicker();
        renderDataTable();
      });
    });
  }

  // Seletor de colunas
  function renderColumnPicker() {
    const container = document.getElementById("columnChips");
    const table = getSelectedTable();
    if (!container || !table) return;

    const visSet = state.visibleColumnsByTable[table.name] || new Set();
    container.innerHTML = table.columns
      .map((c) => {
        const checked = visSet.has(c.name);
        return `
        <label class="col-chip ${checked ? "checked" : ""}">
          <input type="checkbox" data-col="${escapeHtml(c.name)}" ${checked ? "checked" : ""} />
          <span>${escapeHtml(c.name)}</span>
        </label>`;
      })
      .join("");

    container.querySelectorAll("input[type='checkbox']").forEach((cb) => {
      cb.addEventListener("change", () => {
        const colName = cb.getAttribute("data-col");
        if (cb.checked) {
          visSet.add(colName);
        } else if (visSet.size > 1) {
          visSet.delete(colName);
        } else {
          cb.checked = true;
          showToast("Mantenha pelo menos uma coluna visível.");
          return;
        }
        cb.closest(".col-chip").classList.toggle("checked", cb.checked);
        renderDataTable();
      });
    });
  }

  // Tabela principal
  function renderDataTable() {
    const table = getSelectedTable();
    const head = document.getElementById("dataTableHead");
    const body = document.getElementById("dataTableBody");
    const info = document.getElementById("tableInfo");
    const indicator = document.getElementById("pageIndicator");
    const prevBtn = document.getElementById("btnPrevPage");
    const nextBtn = document.getElementById("btnNextPage");
    const titleEl = document.getElementById("selectedTableTitle");
    const subEl = document.getElementById("selectedTableSubtitle");

    if (!table || !head || !body) return;

    const roleText = table.tableRole === "fato" ? "Tabela Fato" : "Tabela Dimensão";
    titleEl.textContent = table.name;
    subEl.textContent = `${roleText} • ${table.columns.length} colunas visíveis no modelo`;

    const visCols = getVisibleColumns(table);
    const allRows = getFilteredSortedRows(table);
    const total = allRows.length;
    const totalPages = Math.max(1, Math.ceil(total / state.pageSize));
    if (state.page > totalPages) state.page = totalPages;

    const start = (state.page - 1) * state.pageSize;
    const pageRows = allRows.slice(start, start + state.pageSize);

    head.innerHTML =
      "<tr>" +
      visCols
        .map((c) => {
          const isNum = ["currency", "number", "percent"].includes(c.formatKind);
          const arrow =
            state.sortCol === c.name ? (state.sortDir === "asc" ? "▲" : "▼") : "↕";
          return `<th class="sortable ${isNum ? "num" : ""}" data-sort="${escapeHtml(c.name)}">${escapeHtml(
            c.name
          )}<span class="sort-indicator">${arrow}</span></th>`;
        })
        .join("") +
      "<th>Ação</th></tr>";

    head.querySelectorAll("th[data-sort]").forEach((th) => {
      th.addEventListener("click", () => {
        const col = th.getAttribute("data-sort");
        if (state.sortCol === col) {
          state.sortDir = state.sortDir === "asc" ? "desc" : "asc";
        } else {
          state.sortCol = col;
          state.sortDir = "asc";
        }
        renderDataTable();
      });
    });

    if (pageRows.length === 0) {
      body.innerHTML = `<tr><td colspan="${visCols.length + 1}" class="empty-state">Nenhum registro encontrado para o filtro atual.</td></tr>`;
    } else {
      body.innerHTML = pageRows
        .map((row, idx) => {
          const cells = visCols
            .map((c) => {
              const isNum = ["currency", "number", "percent"].includes(c.formatKind);
              const rawVal = row[c.name];
              const formatted = formatValue(rawVal, c.formatKind);
              if (c.name.toLowerCase().includes("situacao") || c.name.toLowerCase() === "status") {
                const vLow = String(rawVal || "").toLowerCase();
                let cls = "badge-dim";
                if (vLow.includes("crít") || vLow.includes("crit") || vLow.includes("pend")) cls = "badge-danger";
                else if (vLow.includes("aten") || vLow.includes("andamento") || vLow.includes("anál")) cls = "badge-warning";
                else if (vLow.includes("norm") || vLow.includes("concl") || vLow.includes("ativ")) cls = "badge-success";
                return `<td><span class="badge ${cls}">${escapeHtml(formatted)}</span></td>`;
              }
              return `<td class="${isNum ? "num" : ""}">${escapeHtml(formatted)}</td>`;
            })
            .join("");

          const labelCol =
            visCols.find((c) => c.name.toLowerCase().startsWith("nome_")) ||
            visCols.find((c) => c.formatKind === "text") ||
            visCols[0];
          const refLabel = labelCol ? `${labelCol.name}: ${row[labelCol.name] ?? ""}` : `Linha ${start + idx + 1}`;
          return `<tr>${cells}<td><button type="button" class="btn btn-sm" data-action-ref="${escapeHtml(
            refLabel
          )}">Registrar ação</button></td></tr>`;
        })
        .join("");

      body.querySelectorAll("button[data-action-ref]").forEach((btn) => {
        btn.addEventListener("click", () => {
          const ref = btn.getAttribute("data-action-ref");
          document.getElementById("actTable").value = table.name;
          document.getElementById("actEntityLabel").value = ref;
          switchTab("actions");
          document.getElementById("actTitle").focus();
        });
      });
    }

    info.textContent = `${total} registro${total === 1 ? "" : "s"} • exibindo ${visCols.length} de ${table.columns.length} colunas`;
    indicator.textContent = `Página ${state.page} de ${totalPages}`;
    prevBtn.disabled = state.page <= 1;
    nextBtn.disabled = state.page >= totalPages;
  }

  // Exportação CSV (; + UTF-8 BOM)
  function exportCurrentCsv() {
    const table = getSelectedTable();
    if (!table) return;
    const visCols = getVisibleColumns(table);
    const rows = getFilteredSortedRows(table);
    const escCsv = (val) => {
      const s = String(val ?? "");
      if (/[;"\\n\\r]/.test(s)) return '"' + s.replace(/"/g, '""') + '"';
      return s;
    };
    const header = visCols.map((c) => escCsv(c.name)).join(";");
    const lines = rows.map((r) => visCols.map((c) => escCsv(formatValue(r[c.name], c.formatKind))).join(";"));
    const csv = "\\uFEFF" + [header, ...lines].join("\\r\\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${table.name}.csv`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    showToast(`CSV exportado: ${table.name}.csv`);
  }

  // Estrutura do modelo
  function renderStructure() {
    const measuresEl = document.getElementById("measuresContainer");
    if (measures.length === 0) {
      measuresEl.innerHTML =
        '<div class="empty-state" style="padding:18px">Nenhuma medida DAX encontrada no modelo. Crie medidas no Power BI ou utilize os KPIs sugeridos na aba <strong>Visão Analítica</strong>.</div>';
    } else {
      measuresEl.innerHTML =
        '<div class="table-wrap"><table class="data-table"><thead><tr><th>Medida</th><th>Tabela</th><th>Formato</th><th>Expressão DAX</th></tr></thead><tbody>' +
        measures
          .map(
            (m) => `<tr>
              <td><strong>${escapeHtml(m.name)}</strong></td>
              <td>${escapeHtml(m.table || "—")}</td>
              <td><span class="code-inline">${escapeHtml(m.formatString || "—")}</span></td>
              <td><span class="code-inline">${escapeHtml(m.expression || "—")}</span></td>
            </tr>`
          )
          .join("") +
        "</tbody></table></div>";
    }

    const grid = document.getElementById("tablesStructureGrid");
    grid.innerHTML = tables
      .map(
        (t) => `
      <div class="card" style="margin-bottom:0">
        <div class="card-header">
          <div>
            <h3 class="card-title">${escapeHtml(t.name)}</h3>
            <p class="card-subtitle">${t.columns.length} colunas visíveis • modo ${escapeHtml(t.mode || "import")}</p>
          </div>
          <span class="badge ${t.tableRole === "fato" ? "badge-fact" : "badge-dim"}">
            ${t.tableRole === "fato" ? "Fato" : "Dimensão"}
          </span>
        </div>
        <div class="card-body">
          <div class="col-list">
            ${t.columns
              .map((c) => `<span class="col-tag">${escapeHtml(c.name)}<span>${escapeHtml(c.dataType)}</span></span>`)
              .join("")}
          </div>
        </div>
      </div>`
      )
      .join("");

    const relBody = document.getElementById("relationshipsBody");
    if (relationships.length === 0) {
      relBody.innerHTML =
        '<tr><td colspan="4" class="empty-state">Nenhum relacionamento de negócio encontrado.</td></tr>';
    } else {
      relBody.innerHTML = relationships
        .map(
          (r) => `<tr>
            <td><span class="code-inline">${escapeHtml(r.fromTable)}[${escapeHtml(r.fromColumn)}]</span></td>
            <td><span class="code-inline">${escapeHtml(r.toTable)}[${escapeHtml(r.toColumn)}]</span></td>
            <td>${r.isActive ? '<span class="badge badge-success">Sim</span>' : '<span class="badge badge-dim">Não</span>'}</td>
            <td>${escapeHtml(r.crossFilteringBehavior || "oneDirection")}</td>
          </tr>`
        )
        .join("");
    }
  }

  // Gestão de ações
  function populateActionTables() {
    const sel = document.getElementById("actTable");
    if (!sel) return;
    sel.innerHTML = tables
      .map((t) => `<option value="${escapeHtml(t.name)}">${escapeHtml(t.name)}</option>`)
      .join("");
  }

  function renderActions() {
    const body = document.getElementById("actionsTableBody");
    if (!body) return;
    const q = state.actionSearch.trim().toLowerCase();
    const filtered = state.actions.filter((a) => {
      const okStatus = state.actionStatusFilter === "Todos" || a.status === state.actionStatusFilter;
      const okSearch =
        !q ||
        [a.entity_table, a.entity_label, a.title, a.owner, a.description]
          .join(" ")
          .toLowerCase()
          .includes(q);
      return okStatus && okSearch;
    });

    if (filtered.length === 0) {
      body.innerHTML =
        '<tr><td colspan="6" class="empty-state">Nenhuma ação registrada ainda. Use o formulário acima ou clique em <strong>Registrar ação</strong> em uma linha da tabela.</td></tr>';
      return;
    }

    body.innerHTML = filtered
      .map(
        (a) => `<tr>
          <td>
            <div style="font-weight:600">${escapeHtml(a.entity_label)}</div>
            <div style="font-size:11.5px;color:var(--text-secondary)">${escapeHtml(a.entity_table)}</div>
          </td>
          <td>
            <div style="font-weight:500">${escapeHtml(a.title)}</div>
            ${a.description ? `<div style="font-size:11.5px;color:var(--text-secondary)">${escapeHtml(a.description)}</div>` : ""}
          </td>
          <td>${escapeHtml(a.owner)}</td>
          <td>${escapeHtml(formatValue(a.due_date, "date"))}</td>
          <td>
            <select class="select" style="height:30px;font-size:12px" data-status-id="${escapeHtml(a.id)}">
              <option value="Aberto" ${a.status === "Aberto" ? "selected" : ""}>Aberto</option>
              <option value="Em andamento" ${a.status === "Em andamento" ? "selected" : ""}>Em andamento</option>
              <option value="Concluído" ${a.status === "Concluído" ? "selected" : ""}>Concluído</option>
            </select>
          </td>
          <td>
            <button type="button" class="btn btn-sm btn-danger-ghost" data-delete-id="${escapeHtml(a.id)}">Excluir</button>
          </td>
        </tr>`
      )
      .join("");

    body.querySelectorAll("select[data-status-id]").forEach((sel) => {
      sel.addEventListener("change", () => {
        const id = sel.getAttribute("data-status-id");
        const item = state.actions.find((x) => x.id === id);
        if (item) {
          item.status = sel.value;
          item.updated_at = new Date().toISOString();
          saveActions();
          showToast(`Status atualizado para "${sel.value}".`);
        }
      });
    });

    body.querySelectorAll("button[data-delete-id]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const id = btn.getAttribute("data-delete-id");
        state.actions = state.actions.filter((x) => x.id !== id);
        saveActions();
        renderActions();
        showToast("Ação removida.");
      });
    });
  }

  // Navegação por abas
  function switchTab(tabName) {
    state.activeTab = tabName;
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      const active = btn.getAttribute("data-tab") === tabName;
      btn.classList.toggle("active", active);
      btn.setAttribute("aria-selected", active ? "true" : "false");
    });
    document.querySelectorAll(".tab-panel").forEach((panel) => {
      panel.classList.toggle("active", panel.id === `tab-${tabName}`);
    });
  }

  function bindEvents() {
    document.getElementById("btnThemeToggle").addEventListener("click", () => {
      applyTheme(state.theme === "dark" ? "light" : "dark");
    });

    document.getElementById("btnExportCsv").addEventListener("click", exportCurrentCsv);

    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.getAttribute("data-tab")));
    });

    document.getElementById("tableSearch").addEventListener("input", (e) => {
      state.searchQuery = e.target.value;
      state.page = 1;
      renderDataTable();
    });

    document.getElementById("pageSizeSelect").addEventListener("change", (e) => {
      state.pageSize = parseInt(e.target.value, 10) || 10;
      state.page = 1;
      renderDataTable();
    });

    document.getElementById("btnPrevPage").addEventListener("click", () => {
      if (state.page > 1) {
        state.page -= 1;
        renderDataTable();
      }
    });

    document.getElementById("btnNextPage").addEventListener("click", () => {
      state.page += 1;
      renderDataTable();
    });

    document.getElementById("btnShowAllCols").addEventListener("click", () => {
      const table = getSelectedTable();
      if (!table) return;
      state.visibleColumnsByTable[table.name] = new Set(table.columns.map((c) => c.name));
      renderColumnPicker();
      renderDataTable();
    });

    document.getElementById("btnCompactCols").addEventListener("click", () => {
      const table = getSelectedTable();
      if (!table) return;
      const cols = table.columns.map((c) => c.name);
      state.visibleColumnsByTable[table.name] = new Set(cols.slice(0, Math.min(5, cols.length)));
      renderColumnPicker();
      renderDataTable();
    });

    document.getElementById("actionSearch").addEventListener("input", (e) => {
      state.actionSearch = e.target.value;
      renderActions();
    });

    document.getElementById("actionStatusFilter").addEventListener("change", (e) => {
      state.actionStatusFilter = e.target.value;
      renderActions();
    });

    document.getElementById("actionForm").addEventListener("submit", (e) => {
      e.preventDefault();
      const now = new Date().toISOString();
      const newAction = {
        id: "act_" + Date.now() + "_" + Math.floor(Math.random() * 1000),
        entity_table: document.getElementById("actTable").value,
        entity_label: document.getElementById("actEntityLabel").value.trim(),
        owner: document.getElementById("actOwner").value.trim(),
        title: document.getElementById("actTitle").value.trim(),
        due_date: document.getElementById("actDueDate").value,
        description: document.getElementById("actDescription").value.trim(),
        status: "Aberto",
        created_at: now,
        updated_at: now,
      };
      state.actions.unshift(newAction);
      saveActions();
      renderActions();
      e.target.reset();
      showToast("Ação salva com sucesso!");
    });
  }

  // Inicialização
  initTheme();
  loadActions();
  renderChrome();
  renderKpis();
  renderTablePills();
  renderColumnPicker();
  renderDataTable();
  renderStructure();
  populateActionTables();
  renderActions();
  bindEvents();
})();
"""


def build_schema_sql(app_name: str) -> str:
    return f"""-- Schema PostgreSQL padrão para Gestão de Ações ({app_name})
-- Compatível com o banco PostgreSQL integrado do Fabric App (Power BI Pro).

CREATE TABLE IF NOT EXISTS fabric_app_actions (
    id              BIGSERIAL PRIMARY KEY,
    entity_table    VARCHAR(128) NOT NULL,
    entity_label    VARCHAR(255) NOT NULL,
    title           VARCHAR(255) NOT NULL,
    description     TEXT,
    owner           VARCHAR(160) NOT NULL,
    due_date        DATE NOT NULL,
    status          VARCHAR(40) NOT NULL DEFAULT 'Aberto'
                    CHECK (status IN ('Aberto', 'Em andamento', 'Concluído')),
    created_by      VARCHAR(255),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_fabric_app_actions_status_entity
    ON fabric_app_actions (status, entity_table);
"""


def build_app_readme(app_cfg: dict[str, str], table_count: int, measure_count: int, rel_count: int) -> str:
    return f"""# {app_cfg['appName']} — Fabric App Padrão (Genérico)

Este aplicativo foi gerado automaticamente a partir de `model-metadata.json` e `app-config.json` como uma **base padrão pronta para visualização e testes** (sem dependências de build).

## Dados conectados (configuração do projeto)

- **Workspace Power BI:** `{app_cfg['workspaceName']}`
- **Modelo semântico:** `{app_cfg['semanticModelName']}`
- **Modo de licença:** `{app_cfg['licenseMode']}`
- **Estrutura extraída:** {table_count} tabelas de negócio | {measure_count} medidas DAX | {rel_count} relacionamentos

## O que foi incluído

- **Alternância de tema Claro / Escuro** (salva em `localStorage`, seguindo o `design-system.md`).
- **Cards de KPI** (usando medidas DAX quando existentes ou sugestões automáticas das colunas numéricas das tabelas fato).
- **Explorador de Tabelas** com troca de tabela, seleção de colunas visíveis, busca textual, ordenação, paginação e **exportação CSV** (`;` + UTF-8 BOM).
- **Aba Estrutura do Modelo** com catálogo de tabelas/colunas, medidas DAX e relacionamentos.
- **Aba Gestão de Ações** com cadastro, vínculo direto a partir de qualquer linha da tabela, filtros, atualização de status e exclusão (`localStorage` localmente).
- **Schema PostgreSQL** pronto em `sql/schema.sql` para persistência no banco integrado do Fabric App.

## Como visualizar localmente

**Opção 1 (direto no navegador):** dê um duplo clique em `index.html`.

**Opção 2 (servidor HTTP local):**
```powershell
python -m http.server 8080 -d .
```
Depois acesse `http://localhost:8080`.

## Próximo passo para produção / personalização

- Para conectar ao modelo semântico real (`{app_cfg['semanticModelName']}`) no workspace `{app_cfg['workspaceName']}` com autenticação delegada e persistência PostgreSQL (`sql/schema.sql`), peça ao seu agente de IA para evoluir este projeto usando `PROMPT.md`, `MODEL_METADATA.md` e `standards/fabric-app-rules.md`.
- Se quiser manter compatibilidade com **Power BI Pro**, não utilize Rayfin Functions, File Storage ou acesso anônimo.
"""


def build_production_model_schema(
    app_cfg: dict[str, str],
    visible_tables: list[dict[str, Any]],
    visible_measures: list[dict[str, Any]],
    business_relationships: list[dict[str, Any]],
    report_pages: list[str],
) -> dict[str, Any]:
    """
    Constrói o schema seguro para produção (app/rayfin-app/model-schema.json):
    - ZERO previewRows / dados simulados
    - ZERO expressões DAX brutas (apenas metadados de exibição)
    - ZERO objetos ocultos
    - ZERO IDs de workspace ou item do Fabric
    """
    prod_kpis: list[dict[str, Any]] = []
    if visible_measures:
        for idx, m in enumerate(visible_measures[:4]):
            m_name = str(m.get("name", f"Medida {idx + 1}"))
            m_fmt = str(m.get("formatString") or "")
            low = m_name.lower()
            if "%" in m_fmt or any(k in low for k in ("percent", "ating", "margem", "pct", "taxa")):
                kind = "percent"
            elif "r$" in m_fmt.lower() or "c" in m_fmt.lower()[:1] or any(
                k in low for k in ("valor", "receita", "faturamento", "meta", "revenue", "target", "gap", "lucro", "venda", "custo")
            ):
                kind = "currency"
            else:
                kind = "number"
            prod_kpis.append({
                "id": f"kpi_{idx}",
                "label": m_name,
                "formatKind": kind,
                "isMeasure": True,
                "measureName": m_name,
                "source": f"Medida · {m.get('table', '')}",
            })
    else:
        fact_tables = [t for t in visible_tables if t["tableRole"] == "fato"]
        if not fact_tables:
            fact_tables = visible_tables
        idx = 0
        seen: set[str] = set()
        for t in fact_tables:
            for c in t["columns"]:
                if idx >= 4:
                    break
                cl = c["name"].lower()
                dt = str(c.get("dataType", "")).lower()
                if dt not in ("int64", "double", "decimal", "currency"):
                    continue
                if cl.startswith("id_") or cl == "id" or cl.endswith("_id") or cl.endswith("key"):
                    continue
                label = c["name"].replace("_", " ").title()
                if label in seen:
                    continue
                seen.add(label)
                agg = "AVERAGE" if c.get("formatKind") == "percent" else "SUM"
                prod_kpis.append({
                    "id": f"kpi_{idx}",
                    "label": label,
                    "formatKind": c.get("formatKind", "number"),
                    "isMeasure": False,
                    "tableName": t["name"],
                    "columnName": c["name"],
                    "aggregation": agg,
                    "source": f"{agg}({t['name']}[{c['name']}])",
                })
                idx += 1
        if not prod_kpis and visible_tables:
            t0 = visible_tables[0]
            prod_kpis.append({
                "id": "kpi_0",
                "label": f"Registros ({t0['name']})",
                "formatKind": "number",
                "isMeasure": False,
                "tableName": t0["name"],
                "aggregation": "COUNTROWS",
                "source": f"COUNTROWS({t0['name']})",
            })

    return {
        "app": {
            "appName": app_cfg["appName"],
            "licenseMode": app_cfg["licenseMode"],
            "culture": app_cfg.get("culture", "pt-BR"),
            "sourceFormat": app_cfg.get("sourceFormat", "PBIP / PBIT"),
        },
        "summary": {
            "tablesCount": len(visible_tables),
            "factTablesCount": sum(1 for t in visible_tables if t["tableRole"] == "fato"),
            "dimTablesCount": sum(1 for t in visible_tables if t["tableRole"] == "dimensao"),
            "measuresCount": len(visible_measures),
            "relationshipsCount": len(business_relationships),
            "reportPagesCount": len(report_pages),
        },
        "kpis": prod_kpis,
        "tables": [
            {
                "name": t["name"],
                "mode": t["mode"],
                "tableRole": t["tableRole"],
                "columns": [
                    {
                        "name": c["name"],
                        "dataType": c["dataType"],
                        "formatKind": c["formatKind"],
                        "isKey": bool(c.get("isKey")),
                    }
                    for c in t["columns"]
                ],
            }
            for t in visible_tables
        ],
        "measures": [
            {
                "name": m["name"],
                "table": m["table"],
                "formatString": m.get("formatString"),
                "displayFolder": m.get("displayFolder"),
            }
            for m in visible_measures
        ],
        "relationships": [
            {
                "fromTable": r.get("fromTable", ""),
                "fromColumn": r.get("fromColumn", ""),
                "toTable": r.get("toTable", ""),
                "toColumn": r.get("toColumn", ""),
                "isActive": bool(r.get("isActive", True)),
                "crossFilteringBehavior": r.get("crossFilteringBehavior", "oneDirection"),
            }
            for r in business_relationships
        ],
        "reportPages": report_pages,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Gera um Fabric App padrão (genérico) em app/ a partir de model-metadata.json."
    )
    parser.add_argument(
        "--project-dir",
        type=Path,
        default=None,
        help="Raiz do projeto do app (padrão: pasta pai de scripts/).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Sobrescreve arquivos existentes dentro de app/.",
    )
    args = parser.parse_args()

    project_dir = args.project_dir.resolve() if args.project_dir else Path(__file__).resolve().parent.parent
    app_dir = project_dir / "app"
    metadata_path = project_dir / "model-metadata.json"

    if not metadata_path.exists():
        extractor = project_dir / "scripts" / "extract_metadata.py"
        if extractor.exists():
            print("[..] model-metadata.json não encontrado. Tentando executar extract_metadata.py...")
            proc = subprocess.run([sys.executable, str(extractor)], cwd=str(project_dir))
            if proc.returncode != 0 or not metadata_path.exists():
                print(
                    "[ERRO] Não foi possível gerar model-metadata.json. "
                    "Coloque o modelo .pbip/.pbit em model/ e execute: python .\\scripts\\extract_metadata.py",
                    file=sys.stderr,
                )
                return 1
        else:
            print(
                f"[ERRO] model-metadata.json não encontrado em {project_dir}. "
                "Execute python .\\scripts\\extract_metadata.py primeiro.",
                file=sys.stderr,
            )
            return 1

    app_dir.mkdir(parents=True, exist_ok=True)
    existing_items = [p for p in app_dir.iterdir() if p.name != ".gitkeep"]
    if existing_items and not args.force:
        print(
            f"[ERRO] A pasta '{app_dir}' já contém arquivos. "
            "Use -Force (ou --force) para sobrescrever o aplicativo padrão.",
            file=sys.stderr,
        )
        return 1

    metadata = json.loads(metadata_path.read_text(encoding="utf-8-sig"))
    app_cfg = load_app_config(project_dir, metadata)

    all_tables = metadata.get("tables", [])
    raw_relationships = metadata.get("relationships", [])

    # Filtra apenas tabelas de negócio visíveis
    visible_raw_tables = [t for t in all_tables if not is_hidden_auto_table(t)]
    visible_table_names = {t.get("name") for t in visible_raw_tables}

    # Coleta medidas DAX visíveis (inclusive se estiverem em uma tabela oculta como _Medidas)
    visible_measures: list[dict[str, Any]] = []
    for t in all_tables:
        tname = t.get("name", "")
        for m in t.get("measures", []):
            if not m.get("isHidden"):
                visible_measures.append({
                    "name": m.get("name", ""),
                    "table": tname,
                    "expression": m.get("expression", ""),
                    "formatString": m.get("formatString"),
                    "description": m.get("description"),
                })

    visible_tables: list[dict[str, Any]] = []
    preview_rows: dict[str, list[dict[str, Any]]] = {}
    rng = random.Random(42)

    for t in visible_raw_tables:
        tname = str(t.get("name", ""))
        vis_cols = []
        for c in t.get("columns", []):
            if c.get("isHidden"):
                continue
            cname = str(c.get("name", ""))
            dtype = str(c.get("dataType") or "string")
            vis_cols.append({
                "name": cname,
                "dataType": dtype,
                "formatKind": infer_format_kind(cname, dtype),
                "formatString": c.get("formatString"),
                "isKey": bool(c.get("isKey")),
            })
        role = classify_table(t, raw_relationships)
        visible_tables.append({
            "name": tname,
            "mode": t.get("mode") or "import",
            "tableRole": role,
            "columns": vis_cols,
        })
        preview_rows[tname] = generate_preview_rows(tname, vis_cols, rng, row_count=12)

    # Ordena: tabelas fato primeiro, depois dimensões
    visible_tables.sort(key=lambda x: (0 if x["tableRole"] == "fato" else 1, x["name"].lower()))

    business_relationships = [
        r for r in raw_relationships
        if r.get("fromTable") in visible_table_names and r.get("toTable") in visible_table_names
    ]

    kpis = build_kpis(visible_tables, visible_measures, preview_rows, rng)

    now_str = datetime.now().strftime("%d/%m/%Y %H:%M")
    model_config: dict[str, Any] = {
        "app": app_cfg,
        "isPreviewData": True,
        "generatedAt": now_str,
        "summary": {
            "tablesCount": len(visible_tables),
            "factTablesCount": sum(1 for t in visible_tables if t["tableRole"] == "fato"),
            "dimTablesCount": sum(1 for t in visible_tables if t["tableRole"] == "dimensao"),
            "measuresCount": len(visible_measures),
            "relationshipsCount": len(business_relationships),
            "reportPagesCount": len(metadata.get("reportPages", [])),
        },
        "kpis": kpis,
        "tables": visible_tables,
        "measures": visible_measures,
        "relationships": business_relationships,
        "reportPages": metadata.get("reportPages", []),
        "previewRows": preview_rows,
    }

    data_dir = app_dir / "data"
    sql_dir = app_dir / "sql"
    rayfin_dir = app_dir / "rayfin-app"
    rf_frontend = rayfin_dir / "frontend"
    rf_data = rayfin_dir / "data"
    rf_shared = rayfin_dir / "shared"
    for d in (data_dir, sql_dir, rf_frontend, rf_data, rf_shared):
        d.mkdir(parents=True, exist_ok=True)

    json_text = json.dumps(model_config, indent=2, ensure_ascii=False)
    (data_dir / "model-config.json").write_text(json_text, encoding="utf-8")
    (data_dir / "model-config.js").write_text(f"window.FABRIC_APP_CONFIG = {json_text};\n", encoding="utf-8")
    (app_dir / "styles.css").write_text(build_styles_css(), encoding="utf-8")
    (app_dir / "index.html").write_text(build_index_html(app_cfg["appName"]), encoding="utf-8")
    (app_dir / "app.js").write_text(build_app_js(), encoding="utf-8")
    (sql_dir / "schema.sql").write_text(build_schema_sql(app_cfg["appName"]), encoding="utf-8")

    # Artefatos oficiais Rayfin v2.2.0 para PRODUÇÃO (sem dados simulados / sem DAX bruto)
    prod_schema = build_production_model_schema(
        app_cfg,
        visible_tables,
        visible_measures,
        business_relationships,
        metadata.get("reportPages", []),
    )
    (rayfin_dir / "model-schema.json").write_text(
        json.dumps(prod_schema, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    runtime_default = {
        "mode": "production",
        "connectorName": None,
        "postgresEnabled": False,
        "semanticModelName": app_cfg["semanticModelName"],
        "licenseMode": app_cfg["licenseMode"],
    }
    (rayfin_dir / "runtime-config.json").write_text(
        json.dumps(runtime_default, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (rf_frontend / "dax.ts").write_text(build_rayfin_dax_ts(), encoding="utf-8")
    (rf_frontend / "app.css").write_text(build_rayfin_app_css(), encoding="utf-8")
    (rf_frontend / "App.tsx").write_text(build_rayfin_app_tsx(), encoding="utf-8")
    (rf_data / "FabricAppAction.ts").write_text(build_rayfin_data_entity_ts(), encoding="utf-8")
    (rf_data / "index.ts").write_text(build_rayfin_data_index_ts(), encoding="utf-8")
    (rf_data / "index.empty.ts").write_text(build_rayfin_empty_data_index_ts(), encoding="utf-8")
    (rf_shared / "index.ts").write_text(build_rayfin_shared_index_ts(), encoding="utf-8")
    (rf_shared / "index.empty.ts").write_text(build_rayfin_empty_shared_index_ts(), encoding="utf-8")

    (app_dir / "README.md").write_text(
        build_app_readme(app_cfg, len(visible_tables), len(visible_measures), len(business_relationships)),
        encoding="utf-8",
    )

    print(f"[OK] Fabric App padrão gerado em: {app_dir}")
    print(f"     Workspace Power BI : {app_cfg['workspaceName']}")
    print(f"     Modelo Semântico   : {app_cfg['semanticModelName']}")
    print(
        f"     Estrutura          : {len(visible_tables)} tabelas | "
        f"{len(visible_measures)} medidas | {len(business_relationships)} relacionamentos"
    )
    print(f"     Abrir preview      : {app_dir / 'index.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
