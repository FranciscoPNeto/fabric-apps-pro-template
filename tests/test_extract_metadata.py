import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "_template-pro" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import extract_metadata as em  # noqa: E402


class TestExtractMetadata(unittest.TestCase):
    def _write_pbip_fixture(self, base: Path, stem: str = "demo") -> Path:
        sm = base / f"{stem}.SemanticModel"
        rp = base / f"{stem}.Report"
        (sm / "definition" / "tables").mkdir(parents=True, exist_ok=True)
        (rp / "definition" / "pages" / "p1").mkdir(parents=True, exist_ok=True)

        pbip = base / f"{stem}.pbip"
        pbip.write_text('{"version":"1.0","artifacts":[]}', encoding="utf-8")
        (rp / "definition" / "pages" / "p1" / "page.json").write_text(
            json.dumps({"displayName": "Visão Geral"}), encoding="utf-8"
        )
        (sm / "definition" / "model.tmdl").write_text(
            "model Model\n    culture: pt-BR\n    sourceQueryCulture: pt-BR\n",
            encoding="utf-8",
        )
        (sm / "definition" / "relationships.tmdl").write_text(
            "relationship rel_1\n"
            "    fromColumn: 'Fato Vendas'.id_loja\n"
            "    toColumn: 'Dim Loja'.id_loja\n"
            "relationship rel_auto\n"
            "    fromColumn: 'Fato Vendas'.data_venda\n"
            "    toColumn: LocalDateTable_12345.Date\n",
            encoding="utf-8",
        )
        (sm / "definition" / "tables" / "LocalDateTable_12345.tmdl").write_text(
            "table LocalDateTable_12345\n    isHidden\n    column Date\n        dataType: dateTime\n",
            encoding="utf-8",
        )
        (sm / "definition" / "tables" / "Dim Loja.tmdl").write_text(
            "table 'Dim Loja'\n"
            "    column id_loja\n"
            "        dataType: int64\n"
            "        isKey\n"
            "    column 'Nome da Loja'\n"
            "        dataType: string\n"
            "    column 'Campo Oculto'\n"
            "        dataType: string\n"
            "        isHidden\n"
            "    partition 'Dim Loja' = m\n"
            "        mode: import\n",
            encoding="utf-8",
        )
        (sm / "definition" / "tables" / "Fato Vendas.tmdl").write_text(
            "table 'Fato Vendas'\n"
            "    measure 'Receita Líquida = Real' = ```\n"
            "        VAR _v = SUM('Fato Vendas'[valor_liquido])\n"
            "        RETURN _v\n"
            "        ```\n"
            "        formatString: R$ #,0.00\n"
            "        displayFolder: Financeiro\n"
            "    measure 'Margem Indented' =\n"
            "        VAR _a = SUM('Fato Vendas'[lucro])\n"
            "        VAR _b = SUM('Fato Vendas'[valor_liquido])\n"
            "        RETURN DIVIDE(_a, _b)\n"
            "        formatString: 0.0%\n"
            "    measure '_Aux Oculta' = COUNTROWS('Fato Vendas')\n"
            "        isHidden\n"
            "    column id_loja\n"
            "        dataType: int64\n"
            "    column valor_liquido\n"
            "        dataType: double\n"
            "    column lucro\n"
            "        dataType: double\n"
            "    column data_venda\n"
            "        dataType: dateTime\n"
            "    partition 'Fato Vendas' = m\n"
            "        mode: import\n",
            encoding="utf-8",
        )
        return pbip

    def test_tmdl_filters_autodate_and_parses_multiline_dax_and_special_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            pbip = self._write_pbip_fixture(Path(tmp), "modelo teste")
            kind, sm_dir, rp_dir = em.resolve_input(pbip)
            self.assertEqual(kind, "tmdl")
            meta = em.extract_from_tmdl(sm_dir, rp_dir)

            table_names = [t["name"] for t in meta["tables"]]
            self.assertEqual(sorted(table_names), ["Dim Loja", "Fato Vendas"])
            self.assertNotIn("LocalDateTable_12345", table_names)
            self.assertEqual(len(meta["relationships"]), 1)
            self.assertEqual(meta["reportPages"], ["Visão Geral"])

            fato = next(t for t in meta["tables"] if t["name"] == "Fato Vendas")
            measures = {m["name"]: m for m in fato["measures"]}
            self.assertIn("Receita Líquida = Real", measures)
            self.assertIn("VAR _v =", measures["Receita Líquida = Real"]["expression"])
            self.assertEqual(measures["Receita Líquida = Real"]["displayFolder"], "Financeiro")

            self.assertIn("Margem Indented", measures)
            self.assertIn("DIVIDE(_a, _b)", measures["Margem Indented"]["expression"])
            self.assertEqual(measures["Margem Indented"]["formatString"], "0.0%")
            self.assertTrue(measures["_Aux Oculta"]["isHidden"])

            dim = next(t for t in meta["tables"] if t["name"] == "Dim Loja")
            hidden_cols = [c["name"] for c in dim["columns"] if c["isHidden"]]
            self.assertEqual(hidden_cols, ["Campo Oculto"])

    def test_pbit_extraction(self):
        with tempfile.TemporaryDirectory() as tmp:
            pbit_path = Path(tmp) / "modelo-pbit.pbit"
            schema = {
                "model": {
                    "culture": "pt-BR",
                    "tables": [
                        {
                            "name": "LocalDateTable_abc",
                            "columns": [{"name": "Date", "dataType": "dateTime"}],
                        },
                        {
                            "name": "Vendas",
                            "partitions": [{"mode": "import"}],
                            "columns": [
                                {"name": "RowNumber-1", "type": "rowNumber"},
                                {"name": "Valor", "dataType": "double"},
                            ],
                            "measures": [
                                {
                                    "name": "Total Vendas",
                                    "expression": ["VAR x = SUM(Vendas[Valor])", "RETURN x"],
                                    "formatString": "R$ #,0.00",
                                }
                            ],
                        },
                    ],
                    "relationships": [],
                }
            }
            layout = {"sections": [{"displayName": "Resumo"}]}
            with zipfile.ZipFile(pbit_path, "w") as zf:
                zf.writestr("DataModelSchema", json.dumps(schema).encode("utf-16-le"))
                zf.writestr("Report/Layout", json.dumps(layout).encode("utf-16-le"))

            kind, primary, _ = em.resolve_input(pbit_path)
            self.assertEqual(kind, "pbit")
            meta = em.extract_from_pbit(primary)
            self.assertEqual([t["name"] for t in meta["tables"]], ["Vendas"])
            self.assertEqual(meta["reportPages"], ["Resumo"])
            self.assertEqual(len(meta["tables"][0]["measures"]), 1)
            self.assertIn("RETURN x", meta["tables"][0]["measures"][0]["expression"])

    def test_multiple_models_rejected_without_silent_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self._write_pbip_fixture(base, "modelo-a")
            self._write_pbip_fixture(base, "modelo-b")
            with self.assertRaises(ValueError) as ctx:
                em.resolve_input(base)
            self.assertIn("Múltiplos modelos", str(ctx.exception))

    def test_mixed_semantic_model_and_pbit_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            self._write_pbip_fixture(base, "modelo-a")
            (base / "outro.pbit").write_bytes(b"placeholder")
            with self.assertRaises(ValueError) as ctx:
                em.resolve_input(base)
            self.assertIn("ambíguo", str(ctx.exception).lower())

    def test_pbix_rejected_with_helpful_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            pbix = Path(tmp) / "meu.pbix"
            pbix.write_bytes(b"binary")
            with self.assertRaises(ValueError) as ctx:
                em.resolve_input(pbix)
            self.assertIn(".pbix", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
