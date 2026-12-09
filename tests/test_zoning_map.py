import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from zoning_map import EXPERIENCE, INPUTS, LAYERS, OUTPUT, PARENTS, WEB_MAP, capture, validate


class ZoningMapTests(unittest.TestCase):
    def test_frozen_ledger_covers_all_categories(self):
        data = json.loads(OUTPUT.read_text())
        validate(data)
        self.assertEqual(len(data["layers"]), 9)
        self.assertEqual(len({d["category"] for d in data["layers"] if d["key"] != "sheet-index"}), 6)

    def test_wrong_or_missing_layer_cannot_count_as_coverage(self):
        data = json.loads(OUTPUT.read_text())
        bad = copy.deepcopy(data)
        bad["layers"][2]["layerUrl"] = bad["layers"][0]["layerUrl"]
        with self.assertRaisesRegex(ValueError, "misattributed"):
            validate(bad)
        data["layers"].pop(3)
        with self.assertRaisesRegex(ValueError, "denominator"):
            validate(data)

    def test_geometry_is_not_projection_content(self):
        data = json.loads(OUTPUT.read_text())
        data["layers"][1]["geometry"] = {"type":"Polygon"}
        with self.assertRaisesRegex(ValueError, "extra content"):
            validate(data)

    def test_capture_checks_the_exact_public_experience_chain(self):
        data = {key: {"count": 1} for key in INPUTS}
        data["official-map"] = {"id":EXPERIENCE,"type":"Web Experience","access":"public"}
        data["official-map-config"] = {"dataSources":{"map":{"type":"WEB_MAP","itemId":WEB_MAP}}}
        data["webmap"] = {"id":WEB_MAP,"type":"Web Map","access":"public"}
        nodes = []
        groups = {p:[] for p in PARENTS.values()}
        for category, label, url in LAYERS.values():
            layer = {"title":label,"url":url}
            if category in PARENTS:
                groups[PARENTS[category]].append(layer)
            else:
                nodes.append(layer)
        nodes += [{"title":p,"layers":children} for p, children in groups.items()]
        data["webmap-data"] = {"operationalLayers":nodes}
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            for key, document in data.items():
                (folder / f"{key}.json").write_text(json.dumps(document))
            self.assertEqual(len(capture(folder, "2026-12-09")["layers"]), 9)
            data["official-map-config"]["dataSources"]["map"]["itemId"] = "other-map"
            (folder / "official-map-config.json").write_text(json.dumps(data["official-map-config"]))
            with self.assertRaisesRegex(ValueError, "different web map"):
                capture(folder, "2026-12-09")


if __name__ == "__main__":
    unittest.main()
