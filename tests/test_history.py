import copy
import json
import unittest

from tools import history as h


class HistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest, cls.rows = h.load()

    def test_full_historical_series(self):
        self.assertEqual(self.manifest["includedYears"], list(range(1999, 2025)))
        self.assertEqual(len(self.rows), 7309)
        self.assertEqual(self.rows[0]["enactment"], "0001-99")
        self.assertEqual(self.rows[-1]["enactment"], "0306-24")
        self.assertEqual(self.manifest["totals"]["distinctPrintedEnactmentLabels"], 7308)

    def test_raw_year_typo_and_collision_keep_both(self):
        a = [r for r in self.rows if r["enactment"] == "0170-10"]
        self.assertEqual([r["year"] for r in a], [2009, 2010])
        self.assertEqual(a[0]["fileAsListed"], "090706")
        self.assertEqual(h.document_number(a[0]["documents"][0]), "0170-09")
        self.assertEqual(h.document_number(a[1]["documents"][0]), "0170-10")

    def test_suspicious_label_not_rewritten(self):
        a = [r for r in self.rows if r["enactment"] == "0013-44"]
        self.assertEqual(len(a), 1)
        self.assertEqual(a[0]["year"], 2011)
        self.assertEqual(a[0]["fileAsListed"], "101445")
        self.assertEqual(h.document_number(a[0]["documents"][0]), "0013-11")
        self.assertEqual(a[0]["effectiveAsListed"], "02/17/11")

    def test_corrupt_capture_rejected(self):
        data = (h.DEFAULT / "ordinances.jsonl").read_bytes() + b"\n"
        with self.assertRaisesRegex(h.c.InvalidData, "JSONL hash drift"):
            h.verify_history(self.manifest, data)

    def test_source_manifest_is_cross_checked(self):
        corrupt = copy.deepcopy(self.manifest)
        corrupt["annual"][0]["rows"] = 1
        with self.assertRaisesRegex(h.c.InvalidData, "historical metadata drift"):
            h.verify_history(corrupt, (h.DEFAULT / "ordinances.jsonl").read_bytes())


if __name__ == "__main__":
    unittest.main()
