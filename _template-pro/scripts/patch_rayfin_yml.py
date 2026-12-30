#!/usr/bin/env python3
"""
Utilitário idempotente para atualizar rayfin/rayfin.yml e detectar conectores.

Uso:
    python patch_rayfin_yml.py --file rayfin/rayfin.yml --disable-postgres --pro
    python patch_rayfin_yml.py --file rayfin/rayfin.yml --enable-postgres --pro
    python patch_rayfin_yml.py --file rayfin/rayfin.yml --detect-connector
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


def detect_semantic_model_connector(content: str) -> str | None:
    """Return the sole fabric-semanticmodel connector; reject ambiguity."""
    in_connectors = False
    current_name: str | None = None
    current_type: str | None = None
    matches: list[str] = []

    def check_current() -> str | None:
        if current_type == "fabric-semanticmodel" and current_name:
            return current_name
        return None

    for raw in content.splitlines():
        if re.match(r"^connectors:\s*$", raw):
            in_connectors = True
            current_name = None
            current_type = None
            continue
        if in_connectors and raw and not raw[0].isspace() and not raw.startswith("#"):
            hit = check_current()
            if hit:
                matches.append(hit)
            in_connectors = False
            continue
        if not in_connectors:
            continue

        m_item = re.match(r"^\s*-\s*name:\s*['\"]?([^'\"\s#]+)['\"]?\s*$", raw)
        if m_item:
            hit = check_current()
            if hit:
                matches.append(hit)
            current_name = m_item.group(1)
            current_type = None
            continue

        m_name = re.match(r"^\s+name:\s*['\"]?([^'\"\s#]+)['\"]?\s*$", raw)
        if m_name and current_name is None:
            current_name = m_name.group(1)
            continue

        m_type = re.match(r"^\s+type:\s*['\"]?([^'\"\s#]+)['\"]?\s*$", raw)
        if m_type and current_type is None:
            current_type = m_type.group(1)
            continue

    if in_connectors:
        hit = check_current()
        if hit:
            matches.append(hit)
    if len(matches) > 1:
        raise ValueError("Mais de um conector fabric-semanticmodel: " + ", ".join(matches))
    return matches[0] if matches else None


def _patch_section_lines(
    section_name: str,
    body_lines: list[str],
    postgres_mode: str | None,
    pro: bool,
) -> list[str]:
    """Patches one top-level child block under `services:`."""
    indent = "    "
    for ln in body_lines:
        if ln.strip() and not ln.strip().startswith("#"):
            m = re.match(r"^(\s+)\S", ln)
            if m:
                indent = m.group(1)
            break

    out: list[str] = []

    if section_name == "data" and postgres_mode in ("enable", "disable"):
        enabled_val = "true" if postgres_mode == "enable" else "false"
        saw_enabled = False
        saw_dialect = False
        for ln in body_lines:
            if re.match(r"^\s+enabled:\s*(true|false)\s*$", ln):
                out.append(f"{indent}enabled: {enabled_val}")
                saw_enabled = True
                continue
            if re.match(r"^\s+dialect:\s*.*$", ln):
                if postgres_mode == "enable":
                    out.append(f"{indent}dialect: postgresql")
                    saw_dialect = True
                # When disabling Postgres, intentionally drop dialect line so
                # stale dialect configs do not persist on reused projects.
                continue
            out.append(ln)
        if not saw_enabled:
            out.insert(0, f"{indent}enabled: {enabled_val}")
        if postgres_mode == "enable" and not saw_dialect:
            insert_at = 1 if out and re.match(r"^\s+enabled:", out[0]) else len(out)
            out.insert(insert_at, f"{indent}dialect: postgresql")
        return out

    if pro and section_name in ("storage", "functions"):
        saw_enabled = False
        for ln in body_lines:
            if re.match(r"^\s+enabled:\s*(true|false)\s*$", ln):
                out.append(f"{indent}enabled: false")
                saw_enabled = True
                continue
            out.append(ln)
        if not saw_enabled:
            out.insert(0, f"{indent}enabled: false")
        return out

    if pro and section_name == "staticHosting":
        saw_asset_access = False
        for ln in body_lines:
            if re.match(r"^\s+assetAccess:\s*.*$", ln):
                out.append(f"{indent}assetAccess: protected")
                saw_asset_access = True
                continue
            out.append(ln)
        if not saw_asset_access:
            out.append(f"{indent}assetAccess: protected")
        return out

    return body_lines


def patch_rayfin_yml(
    content: str,
    postgres_mode: str | None = None,
    pro: bool = False,
) -> str:
    """
    Idempotently patches `services:` in rayfin/rayfin.yml without external YAML deps.
    postgres_mode: 'enable' | 'disable' | None
    """
    lines = content.splitlines()
    result: list[str] = []
    i = 0
    n = len(lines)
    saw_services = False

    while i < n:
        raw = lines[i]
        if not re.match(r"^services:\s*$", raw):
            result.append(raw)
            i += 1
            continue

        saw_services = True
        result.append(raw)
        i += 1

        sections_order: list[str] = []
        sections_map: dict[str, list[str]] = {}
        pre_lines: list[str] = []

        while i < n:
            sraw = lines[i]
            if sraw and not sraw[0].isspace() and not sraw.startswith("#"):
                break
            m_sec = re.match(r"^  ([A-Za-z0-9_-]+):\s*$", sraw)
            if m_sec:
                sec_name = m_sec.group(1)
                sections_order.append(sec_name)
                sec_body: list[str] = []
                i += 1
                while i < n:
                    braw = lines[i]
                    if braw and not braw[0].isspace() and not braw.startswith("#"):
                        break
                    if re.match(r"^  ([A-Za-z0-9_-]+):\s*$", braw):
                        break
                    sec_body.append(braw)
                    i += 1
                sections_map[sec_name] = sec_body
            else:
                if not sections_order:
                    pre_lines.append(sraw)
                else:
                    sections_map[sections_order[-1]].append(sraw)
                i += 1

        result.extend(pre_lines)

        # Ensure required sections exist when patching
        if postgres_mode in ("enable", "disable") and "data" not in sections_map:
            sections_order.append("data")
            sections_map["data"] = []
        if pro:
            for req in ("storage", "functions"):
                if req not in sections_map:
                    sections_order.append(req)
                    sections_map[req] = []

        for sec_name in sections_order:
            result.append(f"  {sec_name}:")
            patched = _patch_section_lines(
                sec_name,
                sections_map[sec_name],
                postgres_mode=postgres_mode,
                pro=pro,
            )
            result.extend(patched)

    if not saw_services and (postgres_mode in ("enable", "disable") or pro):
        if result and result[-1].strip():
            result.append("")
        result.append("services:")
        if postgres_mode == "enable":
            result.extend(["  data:", "    enabled: true", "    dialect: postgresql"])
        elif postgres_mode == "disable":
            result.extend(["  data:", "    enabled: false"])
        if pro:
            result.extend([
                "  storage:",
                "    enabled: false",
                "  functions:",
                "    enabled: false",
            ])

    return "\n".join(result).rstrip("\n") + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Atualiza rayfin/rayfin.yml de forma segura e idempotente.")
    parser.add_argument("--file", "-f", type=Path, required=True, help="Caminho para rayfin/rayfin.yml")
    pg_group = parser.add_mutually_exclusive_group()
    pg_group.add_argument("--enable-postgres", action="store_true", help="Habilita services.data com dialect: postgresql")
    pg_group.add_argument("--disable-postgres", action="store_true", help="Desabilita services.data e remove dialect")
    parser.add_argument("--pro", action="store_true", help="Aplica restrições obrigatórias de Power BI Pro")
    parser.add_argument("--detect-connector", action="store_true", help="Imprime o nome do único conector fabric-semanticmodel")
    args = parser.parse_args()

    path = args.file.resolve()
    if not path.exists():
        print(f"[ERRO] Arquivo não encontrado: {path}", file=sys.stderr)
        return 1

    content = path.read_text(encoding="utf-8-sig")

    if args.detect_connector:
        try:
            name = detect_semantic_model_connector(content)
        except ValueError as exc:
            print(f"[ERRO] {exc}", file=sys.stderr)
            return 1
        if name:
            print(name)
        return 0

    pg_mode = "enable" if args.enable_postgres else ("disable" if args.disable_postgres else None)
    updated = patch_rayfin_yml(content, postgres_mode=pg_mode, pro=args.pro)
    path.write_text(updated, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
