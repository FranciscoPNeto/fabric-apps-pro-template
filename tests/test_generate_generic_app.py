import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "_template-pro" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import patch_rayfin_yml as pry  # noqa: E402


SAMPLE_RAYFIN_YML = """id: demo-app
name: demo-app
version: 1.0.0
services:
  auth:
    enabled: true
    fabric:
      enabled: true
  data:
    enabled: false
    path: packages/data
    buildCommand: npm run build
  staticHosting:
    enabled: true
    path: packages/frontend
    folder: dist
    assetAccess: public
  storage:
    enabled: true
  functions:
    enabled: true
connectors:
  - name: sales_model
    type: fabric-semanticmodel
    auth:
      type: delegated
"""


class TestPatchRayfinYml(unittest.TestCase):
    def test_enable_postgres_and_pro_restrictions_idempotent(self):
        once = pry.patch_rayfin_yml(SAMPLE_RAYFIN_YML, postgres_mode="enable", pro=True)
        twice = pry.patch_rayfin_yml(once, postgres_mode="enable", pro=True)
        self.assertEqual(once, twice)
        self.assertIn("  data:\n    enabled: true\n    dialect: postgresql\n", once)
        self.assertIn("  storage:\n    enabled: false\n", once)
        self.assertIn("  functions:\n    enabled: false\n", once)
        self.assertIn("    assetAccess: protected\n", once)

    def test_disable_postgres_removes_dialect_on_reused_project(self):
        enabled = pry.patch_rayfin_yml(SAMPLE_RAYFIN_YML, postgres_mode="enable", pro=True)
        disabled = pry.patch_rayfin_yml(enabled, postgres_mode="disable", pro=True)
        self.assertIn("  data:\n    enabled: false\n", disabled)
        self.assertNotIn("dialect: postgresql", disabled)

    def test_detect_semantic_model_connector(self):
        self.assertEqual(pry.detect_semantic_model_connector(SAMPLE_RAYFIN_YML), "sales_model")
        self.assertIsNone(pry.detect_semantic_model_connector("id: x\nservices:\n  auth:\n    enabled: true\n"))

    def test_multiple_semantic_model_connectors_rejected(self):
        multiple = SAMPLE_RAYFIN_YML + "  - name: another_model\n    type: fabric-semanticmodel\n    auth:\n      type: delegated\n"
        with self.assertRaises(ValueError):
            pry.detect_semantic_model_connector(multiple)


class TestGenerateGenericApp(unittest.TestCase):
    def _run_generator(self, metadata: dict) -> Path:
        tmp = Path(tempfile.mkdtemp())
        (tmp / "app-config.json").write_text(
            json.dumps({
                "appName": "app-teste",
                "workspaceName": "ws-teste",
                "semanticModelName": metadata["modelName"],
                "licenseMode": "Power BI Pro",
            }),
            encoding="utf-8",
        )
        (tmp / "model-metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
        res = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "generate_generic_app.py"), "--project-dir", str(tmp), "--force"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        return tmp

    def test_production_schema_excludes_mock_data_hidden_objects_and_raw_dax(self):
        metadata = {
            "modelName": "Modelo Com Medidas",
            "sourceFormat": "PBIP (TMDL)",
            "culture": "pt-BR",
            "reportPages": ["Página 1"],
            "tables": [
                {
                    "name": "fato_vendas",
                    "isHidden": False,
                    "mode": "import",
                    "columns": [
                        {"name": "id_venda", "dataType": "int64", "isHidden": False, "isKey": True},
                        {"name": "valor_liquido", "dataType": "double", "isHidden": False},
                        {"name": "custo_secreto", "dataType": "double", "isHidden": True},
                    ],
                    "measures": [
                        {
                            "name": "Receita Total",
                            "table": "fato_vendas",
                            "expression": "SUM(fato_vendas[valor_liquido]) * 1.0",
                            "formatString": "R$ #,0.00",
                            "isHidden": False,
                        },
                        {
                            "name": "Medida Interna",
                            "table": "fato_vendas",
                            "expression": "SUM(fato_vendas[custo_secreto])",
                            "isHidden": True,
                        },
                    ],
                },
                {
                    "name": "_tabela_oculta",
                    "isHidden": True,
                    "mode": "import",
                    "columns": [{"name": "x", "dataType": "string", "isHidden": False}],
                    "measures": [],
                },
            ],
            "relationships": [],
        }
        tmp = self._run_generator(metadata)
        prod_schema = json.loads((tmp / "app" / "rayfin-app" / "model-schema.json").read_text(encoding="utf-8"))
        raw_text = json.dumps(prod_schema, ensure_ascii=False)

        self.assertNotIn("previewRows", raw_text)
        self.assertNotIn("custo_secreto", raw_text)
        self.assertNotIn("Medida Interna", raw_text)
        self.assertNotIn("_tabela_oculta", raw_text)
        self.assertNotIn("SUM(fato_vendas[valor_liquido])", raw_text)
        self.assertEqual(prod_schema["kpis"][0]["isMeasure"], True)
        self.assertEqual(prod_schema["kpis"][0]["measureName"], "Receita Total")

        runtime = json.loads((tmp / "app" / "rayfin-app" / "runtime-config.json").read_text(encoding="utf-8"))
        self.assertEqual(runtime["mode"], "production")
        self.assertIsNone(runtime["connectorName"])
        self.assertFalse(runtime["postgresEnabled"])

        preview_html = (tmp / "app" / "index.html").read_text(encoding="utf-8")
        self.assertIn("MODO PREVIEW", preview_html)
        self.assertIn("DADOS SIMULADOS", preview_html)

    def test_model_without_explicit_measures_generates_column_kpis(self):
        metadata = {
            "modelName": "Modelo Sem Medidas",
            "sourceFormat": "PBIP (TMDL)",
            "culture": "pt-BR",
            "reportPages": [],
            "tables": [
                {
                    "name": "fato_pedidos",
                    "isHidden": False,
                    "mode": "import",
                    "columns": [
                        {"name": "id_pedido", "dataType": "int64", "isHidden": False, "isKey": True},
                        {"name": "valor_total", "dataType": "double", "isHidden": False},
                    ],
                    "measures": [],
                }
            ],
            "relationships": [],
        }
        tmp = self._run_generator(metadata)
        prod_schema = json.loads((tmp / "app" / "rayfin-app" / "model-schema.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(prod_schema["kpis"]), 1)
        self.assertFalse(prod_schema["kpis"][0]["isMeasure"])
        self.assertEqual(prod_schema["kpis"][0]["tableName"], "fato_pedidos")
        self.assertEqual(prod_schema["kpis"][0]["columnName"], "valor_total")


if __name__ == "__main__":
    unittest.main()
