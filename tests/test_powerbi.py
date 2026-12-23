import json
import unittest
from pathlib import Path


class Report(unittest.TestCase):
    def test_report_fields(self):
        root = Path("powerbi")
        table = json.loads(
            (root / "Incrementality.SemanticModel/model.bim").read_text()
        )["model"]["tables"][0]
        fields = {v["name"] for v in table["measures"] + table["columns"]}
        visuals = list(root.rglob("visual.json"))
        self.assertEqual(len(visuals), 7)
        for path in visuals:
            roles = json.loads(path.read_text())["visual"]["query"]["queryState"]
            for role in roles.values():
                for field in role["projections"]:
                    self.assertIn(field["queryRef"].split(".")[1], fields)
        self.assertEqual(
            table["partitions"][0]["source"]["expression"].count('"adjusted"'), 60
        )
