#!/usr/bin/env python3
"""
Extrator de metadados de modelos semânticos do Power BI (.pbip/TMDL e .pbit).

Uso:
    python scripts/extract_metadata.py
    python scripts/extract_metadata.py --input caminho/para/modelo_ou_pbit
    python scripts/extract_metadata.py --input caminho/para/modelo --output-dir .

Gera:
    - MODEL_METADATA.md   (documentação estruturada para humanos e agentes de IA)
    - model-metadata.json (metadados em JSON para automação / CI/CD)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any

AUTO_DATE_PREFIXES = ("DateTableTemplate_", "LocalDateTable_")

MEASURE_PROPERTY_PREFIXES = (
    "formatString:",
    "displayFolder:",
    "lineageTag:",
    "annotation ",
    "changedProperty ",
    "extendedProperty ",
    "description:",
    "dataCategory:",
    "kpi:",
    "detailRowsDefinition:",
)


def is_auto_date_table(name: str) -> bool:
    return any(name.startswith(prefix) for prefix in AUTO_DATE_PREFIXES)


def unquote_tmdl_name(raw: str) -> str:
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == "'" and raw[-1] == "'":
        return raw[1:-1].replace("''", "'")
    return raw


def indent_level(line: str) -> int:
    expanded = line.replace("\t", "    ")
    return len(expanded) - len(expanded.lstrip(" "))


def parse_tmdl_model_file(path: Path) -> dict[str, Any]:
    info: dict[str, Any] = {"culture": None, "sourceQueryCulture": None}
    if not path.exists():
        return info
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        stripped = raw.strip()
        if stripped.startswith("culture:"):
            info["culture"] = stripped.split(":", 1)[1].strip()
        elif stripped.startswith("sourceQueryCulture:"):
            info["sourceQueryCulture"] = stripped.split(":", 1)[1].strip()
    return info


def split_table_column(ref: str) -> tuple[str, str]:
    ref = ref.strip()
    if ref.startswith("'"):
        m = re.match(r"^'((?:[^']|'')+)'\.(.+)$", ref)
        if m:
            return m.group(1).replace("''", "'"), unquote_tmdl_name(m.group(2))
    if "." in ref:
        t, c = ref.split(".", 1)
        return unquote_tmdl_name(t), unquote_tmdl_name(c)
    return unquote_tmdl_name(ref), ""


def split_tmdl_name_and_expr(rest: str) -> tuple[str, str]:
    """Splits '<name> = <expr>' safely even when <name> contains '=' inside single quotes."""
    rest = rest.strip()
    if rest.startswith("'"):
        i = 1
        n = len(rest)
        while i < n:
            if rest[i] == "'":
                if i + 1 < n and rest[i + 1] == "'":
                    i += 2
                    continue
                name = rest[1:i].replace("''", "'")
                after = rest[i + 1 :].strip()
                if after.startswith("="):
                    return name, after[1:].strip()
                return name, ""
            i += 1
    if "=" in rest:
        name_part, expr_part = rest.split("=", 1)
        return unquote_tmdl_name(name_part), expr_part.strip()
    return unquote_tmdl_name(rest), ""


def parse_tmdl_relationships(path: Path) -> list[dict[str, Any]]:
    rels: list[dict[str, Any]] = []
    if not path.exists():
        return rels

    current: dict[str, Any] | None = None
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("///"):
            continue
        if stripped.startswith("relationship "):
            if current:
                rels.append(current)
            current = {
                "name": unquote_tmdl_name(stripped[len("relationship "):]),
                "fromTable": "",
                "fromColumn": "",
                "toTable": "",
                "toColumn": "",
                "isActive": True,
                "crossFilteringBehavior": "oneDirection",
            }
            continue
        if current is None:
            continue
        if ":" in stripped:
            key, val = stripped.split(":", 1)
            key = key.strip()
            val = val.strip()
            if key == "fromColumn":
                table, col = split_table_column(val)
                current["fromTable"] = table
                current["fromColumn"] = col
            elif key == "toColumn":
                table, col = split_table_column(val)
                current["toTable"] = table
                current["toColumn"] = col
            elif key == "isActive":
                current["isActive"] = val.lower() != "false"
            elif key == "crossFilteringBehavior":
                current["crossFilteringBehavior"] = val
            elif key in ("fromCardinality", "toCardinality"):
                current[key] = val

    if current:
        rels.append(current)
    return rels


def is_measure_property_line(stripped: str) -> bool:
    if stripped == "isHidden":
        return True
    return any(stripped.startswith(prefix) for prefix in MEASURE_PROPERTY_PREFIXES)


def parse_tmdl_table(path: Path) -> dict[str, Any]:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    table: dict[str, Any] = {
        "name": path.stem,
        "isHidden": False,
        "mode": None,
        "columns": [],
        "measures": [],
    }

    i = 0
    n = len(lines)
    pending_doc: list[str] = []

    while i < n:
        raw = lines[i]
        stripped = raw.strip()
        lvl = indent_level(raw)

        if stripped.startswith("///"):
            pending_doc.append(stripped[3:].strip())
            i += 1
            continue

        if lvl == 0 and stripped.startswith("table "):
            table["name"] = unquote_tmdl_name(stripped[len("table "):])
            pending_doc = []
            i += 1
            continue

        if lvl == 4 and stripped == "isHidden":
            table["isHidden"] = True
            pending_doc = []
            i += 1
            continue

        # Measure block
        if lvl == 4 and stripped.startswith("measure "):
            desc = " ".join(pending_doc).strip() or None
            pending_doc = []
            rest = stripped[len("measure "):]
            measure_name, expr_inline = split_tmdl_name_and_expr(rest)
            expr_lines: list[str] = []
            in_backticks = expr_inline == "```"

            if expr_inline and not in_backticks:
                expr_lines.append(expr_inline)

            measure: dict[str, Any] = {
                "name": measure_name,
                "table": table["name"],
                "expression": "",
                "formatString": None,
                "displayFolder": None,
                "isHidden": False,
                "description": desc,
            }

            i += 1
            collecting_multiline = (not expr_inline) or in_backticks
            while i < n:
                sub_raw = lines[i]
                sub_stripped = sub_raw.strip()
                sub_lvl = indent_level(sub_raw)

                if sub_stripped and sub_lvl <= 4:
                    break

                if in_backticks:
                    if sub_stripped == "```":
                        in_backticks = False
                        collecting_multiline = False
                    else:
                        expr_lines.append(sub_raw.lstrip("\t "))
                    i += 1
                    continue

                if not sub_stripped:
                    if collecting_multiline and expr_lines:
                        expr_lines.append("")
                    i += 1
                    continue

                # Stop collecting indentation-based multiline DAX when a known
                # TMDL measure property starts at level 8 (or when expr already
                # started inline and this is a property).
                if sub_lvl == 8 and is_measure_property_line(sub_stripped):
                    collecting_multiline = False
                    if sub_stripped == "isHidden":
                        measure["isHidden"] = True
                    elif sub_stripped.startswith("formatString:"):
                        measure["formatString"] = sub_stripped.split(":", 1)[1].strip()
                    elif sub_stripped.startswith("displayFolder:"):
                        measure["displayFolder"] = sub_stripped.split(":", 1)[1].strip()
                    elif sub_stripped.startswith("description:") and not measure["description"]:
                        measure["description"] = sub_stripped.split(":", 1)[1].strip()
                    i += 1
                    continue

                if collecting_multiline and sub_lvl > 4:
                    expr_lines.append(sub_raw.lstrip("\t"))
                    i += 1
                    continue

                # Any remaining property line after expression ended
                if sub_stripped == "isHidden":
                    measure["isHidden"] = True
                elif sub_stripped.startswith("formatString:"):
                    measure["formatString"] = sub_stripped.split(":", 1)[1].strip()
                elif sub_stripped.startswith("displayFolder:"):
                    measure["displayFolder"] = sub_stripped.split(":", 1)[1].strip()
                elif sub_stripped.startswith("description:") and not measure["description"]:
                    measure["description"] = sub_stripped.split(":", 1)[1].strip()
                i += 1

            # Strip trailing blank lines from multiline DAX
            while expr_lines and not expr_lines[-1].strip():
                expr_lines.pop()
            measure["expression"] = "\n".join(expr_lines).strip()
            table["measures"].append(measure)
            continue

        # Column block
        if lvl == 4 and stripped.startswith("column "):
            desc = " ".join(pending_doc).strip() or None
            pending_doc = []
            rest = stripped[len("column "):]
            col_name, expr_inline = split_tmdl_name_and_expr(rest)
            is_calculated = bool(expr_inline) or rest.rstrip().endswith("=")
            col: dict[str, Any] = {
                "name": col_name,
                "dataType": None,
                "isKey": False,
                "isHidden": False,
                "isCalculated": is_calculated,
                "formatString": None,
                "summarizeBy": None,
                "sortByColumn": None,
                "description": desc,
            }
            i += 1
            while i < n:
                sub_raw = lines[i]
                sub_stripped = sub_raw.strip()
                sub_lvl = indent_level(sub_raw)
                if sub_stripped and sub_lvl <= 4:
                    break
                if sub_stripped == "isHidden":
                    col["isHidden"] = True
                elif sub_stripped == "isKey":
                    col["isKey"] = True
                elif sub_stripped.startswith("dataType:"):
                    col["dataType"] = sub_stripped.split(":", 1)[1].strip()
                elif sub_stripped.startswith("formatString:"):
                    col["formatString"] = sub_stripped.split(":", 1)[1].strip()
                elif sub_stripped.startswith("summarizeBy:"):
                    col["summarizeBy"] = sub_stripped.split(":", 1)[1].strip()
                elif sub_stripped.startswith("sortByColumn:"):
                    col["sortByColumn"] = unquote_tmdl_name(sub_stripped.split(":", 1)[1])
                i += 1
            table["columns"].append(col)
            continue

        # Partition block (to detect import/directQuery mode)
        if lvl == 4 and stripped.startswith("partition "):
            pending_doc = []
            i += 1
            while i < n:
                sub_raw = lines[i]
                sub_stripped = sub_raw.strip()
                sub_lvl = indent_level(sub_raw)
                if sub_stripped and sub_lvl <= 4:
                    break
                if sub_stripped.startswith("mode:"):
                    table["mode"] = sub_stripped.split(":", 1)[1].strip()
                i += 1
            continue

        pending_doc = []
        i += 1

    return table


def parse_tmdl_expressions(path: Path) -> list[dict[str, Any]]:
    expressions: list[dict[str, Any]] = []
    if not path.exists():
        return expressions
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        if indent_level(raw) == 0 and raw.strip().startswith("expression "):
            rest = raw.strip()[len("expression "):]
            name, val = split_tmdl_name_and_expr(rest)
            is_param = "IsParameterQuery = true" in val or "IsParameterQuery=true" in val
            expressions.append({
                "name": name,
                "isParameter": is_param,
                "definitionPreview": val[:160] if val else "(multi-line M expression)",
            })
    return expressions


def extract_pbip_report_pages(report_dir: Path | None) -> list[str]:
    pages: list[str] = []
    if not report_dir or not report_dir.exists():
        return pages

    # PBIR format: definition/pages/*/page.json
    pages_dir = report_dir / "definition" / "pages"
    if pages_dir.exists():
        for page_json in sorted(pages_dir.glob("*/page.json")):
            try:
                data = json.loads(page_json.read_text(encoding="utf-8-sig"))
                display = data.get("displayName") or data.get("name")
                if display:
                    pages.append(str(display))
            except Exception:
                pass
        if pages:
            return pages

    # Legacy PBIP report.json
    legacy_report = report_dir / "report.json"
    if legacy_report.exists():
        try:
            data = json.loads(legacy_report.read_text(encoding="utf-8-sig"))
            for section in data.get("sections", []):
                display = section.get("displayName") or section.get("name")
                if display:
                    pages.append(str(display))
        except Exception:
            pass
    return pages


def extract_from_tmdl(semantic_model_dir: Path, report_dir: Path | None = None) -> dict[str, Any]:
    definition_dir = semantic_model_dir / "definition"
    if not definition_dir.exists():
        raise FileNotFoundError(f"Pasta 'definition/' não encontrada em {semantic_model_dir}")

    model_info = parse_tmdl_model_file(definition_dir / "model.tmdl")
    raw_relationships = parse_tmdl_relationships(definition_dir / "relationships.tmdl")
    expressions = parse_tmdl_expressions(definition_dir / "expressions.tmdl")

    tables_dir = definition_dir / "tables"
    tables: list[dict[str, Any]] = []
    if tables_dir.exists():
        for tmdl_file in sorted(tables_dir.glob("*.tmdl")):
            parsed = parse_tmdl_table(tmdl_file)
            if is_auto_date_table(parsed["name"]):
                continue
            tables.append(parsed)

    relationships = [
        r for r in raw_relationships
        if not is_auto_date_table(str(r.get("fromTable", "")))
        and not is_auto_date_table(str(r.get("toTable", "")))
    ]

    model_name = semantic_model_dir.name
    if model_name.endswith(".SemanticModel"):
        model_name = model_name[: -len(".SemanticModel")]

    pages = extract_pbip_report_pages(report_dir) if report_dir else []

    return {
        "sourceFormat": "PBIP (TMDL)",
        "sourcePath": str(semantic_model_dir),
        "modelName": model_name,
        "culture": model_info.get("culture"),
        "sourceQueryCulture": model_info.get("sourceQueryCulture"),
        "extractedAt": datetime.now().isoformat(timespec="seconds"),
        "tables": tables,
        "relationships": relationships,
        "expressions": expressions,
        "reportPages": pages,
    }


def decode_zip_json(raw_bytes: bytes) -> dict[str, Any]:
    for enc in ("utf-16-le", "utf-16", "utf-8-sig", "utf-8"):
        try:
            text = raw_bytes.decode(enc).lstrip("\ufeff\x00")
            return json.loads(text)
        except Exception:
            continue
    raise ValueError("Não foi possível decodificar o JSON interno do arquivo .pbit.")


def normalize_expr(expr: Any) -> str:
    if isinstance(expr, list):
        return "\n".join(str(x) for x in expr).strip()
    if isinstance(expr, str):
        return expr.strip()
    return ""


def extract_from_pbit(pbit_path: Path) -> dict[str, Any]:
    with zipfile.ZipFile(pbit_path, "r") as zf:
        names = zf.namelist()
        if "DataModelSchema" not in names:
            raise ValueError(
                f"O arquivo {pbit_path.name} não contém 'DataModelSchema'. "
                "Confirme se é um arquivo .pbit válido exportado pelo Power BI Desktop."
            )
        schema = decode_zip_json(zf.read("DataModelSchema"))

        pages: list[str] = []
        if "Report/Layout" in names:
            try:
                layout = decode_zip_json(zf.read("Report/Layout"))
                for section in layout.get("sections", []):
                    display = section.get("displayName") or section.get("name")
                    if display:
                        pages.append(str(display))
            except Exception:
                pass

    model = schema.get("model", {})
    tables: list[dict[str, Any]] = []
    for t in model.get("tables", []):
        t_name = str(t.get("name", ""))
        if is_auto_date_table(t_name):
            continue
        partitions = t.get("partitions", [])
        mode = partitions[0].get("mode") if partitions else None

        cols = []
        for c in t.get("columns", []):
            if c.get("type") == "rowNumber":
                continue
            cols.append({
                "name": str(c.get("name", "")),
                "dataType": c.get("dataType"),
                "isKey": bool(c.get("isKey", False)),
                "isHidden": bool(c.get("isHidden", False)),
                "isCalculated": c.get("type") == "calculated",
                "formatString": c.get("formatString"),
                "summarizeBy": c.get("summarizeBy"),
                "sortByColumn": c.get("sortByColumn"),
                "description": c.get("description"),
            })

        measures = []
        for m in t.get("measures", []):
            measures.append({
                "name": str(m.get("name", "")),
                "table": t_name,
                "expression": normalize_expr(m.get("expression")),
                "formatString": m.get("formatString"),
                "displayFolder": m.get("displayFolder"),
                "isHidden": bool(m.get("isHidden", False)),
                "description": m.get("description"),
            })

        tables.append({
            "name": t_name,
            "isHidden": bool(t.get("isHidden", False)),
            "mode": mode,
            "columns": cols,
            "measures": measures,
        })

    relationships = []
    for r in model.get("relationships", []):
        if is_auto_date_table(str(r.get("fromTable", ""))) or is_auto_date_table(str(r.get("toTable", ""))):
            continue
        relationships.append({
            "name": str(r.get("name", "")),
            "fromTable": str(r.get("fromTable", "")),
            "fromColumn": str(r.get("fromColumn", "")),
            "toTable": str(r.get("toTable", "")),
            "toColumn": str(r.get("toColumn", "")),
            "isActive": bool(r.get("isActive", True)),
            "crossFilteringBehavior": r.get("crossFilteringBehavior", "oneDirection"),
        })

    expressions = []
    for e in model.get("expressions", []):
        expr_str = normalize_expr(e.get("expression"))
        expressions.append({
            "name": str(e.get("name", "")),
            "isParameter": "IsParameterQuery=true" in expr_str or "IsParameterQuery = true" in expr_str,
            "definitionPreview": expr_str[:160].replace("\n", " "),
        })

    return {
        "sourceFormat": "PBIT (DataModelSchema)",
        "sourcePath": str(pbit_path),
        "modelName": pbit_path.stem,
        "culture": model.get("culture"),
        "sourceQueryCulture": model.get("sourceQueryCulture"),
        "extractedAt": datetime.now().isoformat(timespec="seconds"),
        "tables": tables,
        "relationships": relationships,
        "expressions": expressions,
        "reportPages": pages,
    }


def sanitize_mermaid_id(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]", "_", name)


def render_markdown(meta: dict[str, Any]) -> str:
    tables = meta.get("tables", [])
    relationships = meta.get("relationships", [])
    expressions = meta.get("expressions", [])
    pages = meta.get("reportPages", [])

    all_measures = [m for t in tables for m in t.get("measures", [])]
    visible_measures = [m for m in all_measures if not m.get("isHidden")]
    hidden_measures = [m for m in all_measures if m.get("isHidden")]

    lines: list[str] = [
        f"# Metadados do Modelo Semântico — {meta.get('modelName', 'Sem nome')}",
        "",
        f"> Gerado automaticamente por `scripts/extract_metadata.py` em `{meta.get('extractedAt')}`.",
        "",
        "## Resumo",
        "",
        "| Propriedade | Valor |",
        "| --- | --- |",
        f"| Formato de origem | `{meta.get('sourceFormat')}` |",
        f"| Cultura | `{meta.get('culture') or 'não informada'}` |",
        f"| Tabelas | {len(tables)} |",
        f"| Medidas DAX (visíveis / ocultas) | {len(all_measures)} ({len(visible_measures)} visíveis, {len(hidden_measures)} ocultas) |",
        f"| Relacionamentos | {len(relationships)} |",
        f"| Páginas do relatório | {len(pages)} |",
        "",
    ]

    if pages:
        lines.extend(["## Páginas do relatório", ""])
        for p in pages:
            lines.append(f"- {p}")
        lines.append("")

    # Measures
    lines.extend(["## Medidas DAX", ""])
    if not all_measures:
        lines.append("_Nenhuma medida DAX encontrada no modelo._")
        lines.append("")
    else:
        lines.extend([
            "| Medida | Tabela | Pasta | Formato | Oculta | Expressão DAX |",
            "| --- | --- | --- | --- | --- | --- |",
        ])
        for m in all_measures:
            expr_one_line = " ".join(m.get("expression", "").split()).replace("|", "\\|")
            fmt = (m.get("formatString") or "—").replace("|", "\\|")
            folder = m.get("displayFolder") or "—"
            hidden = "Sim" if m.get("isHidden") else "Não"
            lines.append(
                f"| `{m['name']}` | `{m['table']}` | {folder} | `{fmt}` | {hidden} | `{expr_one_line}` |"
            )
        lines.append("")

    # Relationships
    lines.extend(["## Relacionamentos", ""])
    if not relationships:
        lines.append("_Nenhum relacionamento encontrado no modelo._")
        lines.append("")
    else:
        lines.extend([
            "| Origem (N) | Destino (1) | Ativo | Direção do filtro |",
            "| --- | --- | --- | --- |",
        ])
        for r in relationships:
            active = "Sim" if r.get("isActive", True) else "Não"
            direction = r.get("crossFilteringBehavior", "oneDirection")
            lines.append(
                f"| `{r['fromTable']}[{r['fromColumn']}]` | `{r['toTable']}[{r['toColumn']}]` | {active} | `{direction}` |"
            )
        lines.append("")
        lines.append("```mermaid")
        lines.append("erDiagram")
        for r in relationships:
            ft = sanitize_mermaid_id(r["fromTable"])
            tt = sanitize_mermaid_id(r["toTable"])
            label = f"{r['fromColumn']} -> {r['toColumn']}"
            lines.append(f'    {tt} ||--o{{ {ft} : "{label}"')
        lines.append("```")
        lines.append("")

    # Tables & Columns
    lines.extend(["## Tabelas e Colunas", ""])
    for t in tables:
        mode_tag = f" (`{t['mode']}`)" if t.get("mode") else ""
        hidden_tag = " *(oculta)*" if t.get("isHidden") else ""
        lines.append(f"### `{t['name']}`{mode_tag}{hidden_tag}")
        lines.append("")
        if not t.get("columns"):
            lines.append("_Sem colunas listadas._")
            lines.append("")
            continue
        lines.extend([
            "| Coluna | Tipo | Chave | Oculta | Ordenada por | Formato |",
            "| --- | --- | --- | --- | --- | --- |",
        ])
        for c in t["columns"]:
            dtype = c.get("dataType") or "—"
            is_key = "Sim" if c.get("isKey") else "Não"
            is_hidden = "Sim" if c.get("isHidden") else "Não"
            sort_by = f"`{c['sortByColumn']}`" if c.get("sortByColumn") else "—"
            fmt = f"`{c['formatString']}`" if c.get("formatString") else "—"
            lines.append(f"| `{c['name']}` | `{dtype}` | {is_key} | {is_hidden} | {sort_by} | {fmt} |")
        lines.append("")

    # Expressions / Parameters
    if expressions:
        lines.extend(["## Parâmetros e Expressões Power Query", ""])
        lines.extend([
            "| Nome | Parâmetro | Prévia |",
            "| --- | --- | --- |",
        ])
        for e in expressions:
            is_p = "Sim" if e.get("isParameter") else "Não"
            preview = (e.get("definitionPreview") or "").replace("|", "\\|")
            lines.append(f"| `{e['name']}` | {is_p} | `{preview}` |")
        lines.append("")

    return "\n".join(lines)


def resolve_input(input_path: Path) -> tuple[str, Path, Path | None]:
    if not input_path.exists():
        raise FileNotFoundError(f"Caminho não encontrado: {input_path}")

    if input_path.is_file():
        suffix = input_path.suffix.lower()
        if suffix == ".pbit":
            return "pbit", input_path, None
        if suffix == ".pbix":
            raise ValueError(
                f"'{input_path.name}' é um arquivo .pbix (modelo interno binário). "
                "Abra-o no Power BI Desktop e salve uma cópia como .pbit ou .pbip antes de extrair."
            )
        if suffix == ".pbip":
            parent = input_path.parent
            stem = input_path.stem
            exact_sm = parent / f"{stem}.SemanticModel"
            exact_rp = parent / f"{stem}.Report"
            if exact_sm.is_dir() and (exact_sm / "definition").exists():
                return "tmdl", exact_sm, exact_rp if exact_rp.is_dir() else None

            sm_dirs = sorted(p for p in parent.iterdir() if p.is_dir() and p.name.endswith(".SemanticModel"))
            if len(sm_dirs) == 1:
                report_dirs = sorted(p for p in parent.iterdir() if p.is_dir() and p.name.endswith(".Report"))
                rp = exact_rp if exact_rp.is_dir() else (report_dirs[0] if len(report_dirs) == 1 else None)
                return "tmdl", sm_dirs[0], rp
            if len(sm_dirs) > 1:
                listed = ", ".join(p.name for p in sm_dirs)
                raise ValueError(
                    f"Múltiplas pastas .SemanticModel encontradas junto a '{input_path.name}' "
                    f"e nenhuma corresponde exatamente a '{stem}.SemanticModel': {listed}. "
                    "Informe diretamente a pasta .SemanticModel desejada via --input."
                )
            raise FileNotFoundError(
                f"Pasta '{stem}.SemanticModel' não encontrada ao lado de '{input_path.name}'."
            )
        raise ValueError(f"Extensão não suportada: {input_path.suffix}. Use .pbit ou .pbip/.SemanticModel.")

    # Directory: direct .SemanticModel folder
    if input_path.name.endswith(".SemanticModel") and (input_path / "definition").exists():
        stem = input_path.name[: -len(".SemanticModel")]
        exact_rp = input_path.parent / f"{stem}.Report"
        if exact_rp.is_dir():
            return "tmdl", input_path, exact_rp
        report_candidates = sorted(p for p in input_path.parent.glob("*.Report") if p.is_dir())
        return "tmdl", input_path, report_candidates[0] if len(report_candidates) == 1 else None

    # Directory containing *.SemanticModel and/or *.pbit
    sm_dirs = sorted(p for p in input_path.iterdir() if p.is_dir() and p.name.endswith(".SemanticModel"))
    pbits = sorted(input_path.glob("*.pbit"))

    if len(sm_dirs) > 1:
        listed = ", ".join(p.name for p in sm_dirs)
        raise ValueError(
            f"Múltiplos modelos .SemanticModel encontrados em '{input_path}': {listed}. "
            "Informe explicitamente qual modelo usar com --input <pasta.SemanticModel>."
        )
    if len(pbits) > 1:
        listed = ", ".join(p.name for p in pbits)
        raise ValueError(
            f"Múltiplos arquivos .pbit encontrados em '{input_path}': {listed}. "
            "Informe explicitamente qual arquivo usar com --input <arquivo.pbit>."
        )
    if len(sm_dirs) == 1 and len(pbits) == 1:
        raise ValueError(
            f"Modelo ambíguo em '{input_path}': encontrados tanto '{sm_dirs[0].name}' quanto '{pbits[0].name}'. "
            "Informe explicitamente qual deseja extrair com --input."
        )

    if len(sm_dirs) == 1:
        sm = sm_dirs[0]
        stem = sm.name[: -len(".SemanticModel")]
        exact_rp = input_path / f"{stem}.Report"
        if exact_rp.is_dir():
            return "tmdl", sm, exact_rp
        report_dirs = sorted(p for p in input_path.iterdir() if p.is_dir() and p.name.endswith(".Report"))
        return "tmdl", sm, report_dirs[0] if len(report_dirs) == 1 else None

    if len(pbits) == 1:
        return "pbit", pbits[0], None

    # Directory containing only *.pbix -> helpful error
    pbixs = sorted(input_path.glob("*.pbix"))
    if pbixs:
        raise ValueError(
            f"Encontrado apenas '{pbixs[0].name}' (.pbix). O formato .pbix armazena o modelo em binário. "
            "No Power BI Desktop, use Arquivo -> Salvar como -> .pbit ou .pbip e coloque o resultado em model/."
        )

    raise FileNotFoundError(
        f"Nenhum projeto .pbip (.SemanticModel) ou arquivo .pbit encontrado em {input_path}."
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extrai metadados de um modelo Power BI (.pbip/TMDL ou .pbit) para MODEL_METADATA.md e JSON."
    )
    parser.add_argument(
        "--input",
        "-i",
        type=Path,
        default=None,
        help="Caminho para .pbit, .pbip, pasta .SemanticModel ou pasta model/ (padrão: ./model).",
    )
    parser.add_argument(
        "--output-dir",
        "-o",
        type=Path,
        default=None,
        help="Diretório de saída para MODEL_METADATA.md e model-metadata.json (padrão: raiz do projeto).",
    )
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parent.parent
    target_input = args.input.resolve() if args.input else (project_root / "model")
    output_dir = args.output_dir.resolve() if args.output_dir else project_root

    try:
        kind, primary_path, report_dir = resolve_input(target_input)
        if kind == "tmdl":
            metadata = extract_from_tmdl(primary_path, report_dir)
        else:
            metadata = extract_from_pbit(primary_path)
    except Exception as exc:
        print(f"[ERRO] {exc}", file=sys.stderr)
        return 1

    output_dir.mkdir(parents=True, exist_ok=True)
    md_path = output_dir / "MODEL_METADATA.md"
    json_path = output_dir / "model-metadata.json"

    md_path.write_text(render_markdown(metadata), encoding="utf-8")
    json_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")

    total_measures = sum(len(t["measures"]) for t in metadata["tables"])
    print(f"[OK] Metadados extraídos de: {metadata['sourceFormat']} ({metadata['modelName']})")
    print(
        f"     Tabelas: {len(metadata['tables'])} | "
        f"Medidas: {total_measures} | "
        f"Relacionamentos: {len(metadata['relationships'])} | "
        f"Páginas: {len(metadata['reportPages'])}"
    )
    print(f"     Markdown: {md_path}")
    print(f"     JSON:     {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
