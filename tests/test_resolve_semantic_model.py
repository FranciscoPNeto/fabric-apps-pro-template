import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_template-pro" / "scripts"))
from resolve_semantic_model import resolve


class TestResolveSemanticModel(unittest.TestCase):
    def setUp(self):
        self.a = {"displayName": "Sales", "workspaceName": "Target", "workspaceId": "w1", "itemId": "m1"}
        self.b = {"displayName": "Sales", "workspaceName": "Other", "workspaceId": "w2", "itemId": "m2"}

    def test_exact_workspace(self):
        self.assertEqual(resolve([self.b, self.a], model_name="Sales", workspace_name="Target"), self.a)

    def test_no_cross_workspace_fallback(self):
        with self.assertRaises(ValueError):
            resolve([self.b], model_name="Sales", workspace_name="Target")

    def test_no_fuzzy_model_fallback(self):
        with self.assertRaises(ValueError):
            resolve([self.a], model_name="Sale", workspace_name="Target")

    def test_ambiguous_results_rejected(self):
        with self.assertRaises(ValueError):
            resolve([self.a, dict(self.a, itemId="m3")], model_name="Sales", workspace_name="Target")

    def test_explicit_ids_respected(self):
        self.assertEqual(resolve([self.a, self.b], model_name="Sales", workspace_id="W2", item_id="M2"), self.b)
        with self.assertRaises(ValueError):
            resolve([self.a], model_name="Sales", workspace_id="w1", item_id="m2")


if __name__ == "__main__":
    unittest.main()
