"""Resolve exatamente um resultado do Rayfin connector search; sem fallback."""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any
from pathlib import Path


def resolve(sources: list[dict[str, Any]], *, model_name: str,
            workspace_name: str = "", workspace_id: str = "",
            item_id: str = "") -> dict[str, Any]:
    def same(a: Any, b: str) -> bool:
        return isinstance(a, str) and a.casefold() == b.casefold()

    if not workspace_id and not workspace_name:
        raise ValueError("Informe o workspace do modelo semântico.")
    matches = [
        source for source in sources
        if same(source.get("displayName"), model_name)
        and (same(source.get("workspaceId"), workspace_id) if workspace_id
             else same(source.get("workspaceName"), workspace_name))
        and (not item_id or same(source.get("itemId"), item_id))
    ]
    if len(matches) != 1:
        raise ValueError(
            f"Esperado exatamente um modelo '{model_name}' no workspace "
            f"'{workspace_id or workspace_name}'; encontrados: {len(matches)}. "
            "Confira os nomes ou informe -WorkspaceId e -SemanticModelId."
        )
    selected = matches[0]
    if not selected.get("workspaceId") or not selected.get("itemId"):
        raise ValueError("Resultado do Rayfin sem workspaceId ou itemId.")
    return selected


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-name", required=True)
    parser.add_argument("--workspace-name", default="")
    parser.add_argument("--workspace-id", default="")
    parser.add_argument("--item-id", default="")
    parser.add_argument("--input", type=Path, help="Arquivo JSON UTF-8 (opcional)")
    args = parser.parse_args()
    try:
        payload = (json.loads(args.input.read_text(encoding="utf-8-sig"))
                   if args.input else json.load(sys.stdin))
        selected = resolve(payload["sources"], model_name=args.model_name,
                           workspace_name=args.workspace_name,
                           workspace_id=args.workspace_id, item_id=args.item_id)
        print(json.dumps(selected, ensure_ascii=True))
        return 0
    except (ValueError, KeyError, TypeError, AttributeError, OSError) as exc:
        print(f"[ERRO] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
