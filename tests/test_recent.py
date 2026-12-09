import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from recent import EVIDENCE_KIND, FAMILY, HEADER, HOUSING, OUTPUT, validate


class SelectedSignedEnactmentsTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(OUTPUT.read_text())
        self.by_enactment = {d["enactment"]: d for d in self.data["documents"]}

    def test_complete_frozen_evidence_validates(self):
        validate(self.data)
        self.assertEqual(len(self.by_enactment), 8)

    def test_effective_and_operative_dates_are_distinct(self):
        housing = self.by_enactment[HOUSING]
        self.assertEqual(housing["boardRegisterEffectiveDate"], "2025-12-22")
        self.assertEqual(housing["operativeClauses"][0]["operativeDate"], "2026-01-01")
        housing["operativeClauses"][0]["operativeDate"] = "2025-12-22"
        with self.assertRaisesRegex(ValueError, "infer an operative date"):
            validate(self.data)

    def test_coastal_cannot_inherit_noncoastal_operative_date(self):
        zoning = self.by_enactment[FAMILY]
        zoning["operativeClauses"][1]["operativeDate"] = zoning["operativeClauses"][0]["operativeDate"]
        with self.assertRaisesRegex(ValueError, "infer an operative date"):
            validate(self.data)

    def test_incorporation_is_not_a_printed_code_corpus(self):
        building = self.by_enactment["0231-25"]
        building["headings"] = [{"code":"sf_building","section":"101A","page":4,
                                "textLayerLine":12,"kind":EVIDENCE_KIND}]
        with self.assertRaisesRegex(ValueError, "incorporation by reference"):
            validate(self.data)

    def test_known_heading_and_wrong_group(self):
        zoning = self.by_enactment[FAMILY]
        entry = next(x for x in zoning["headings"] if x["page"] == 463)
        self.assertEqual((entry["code"],entry["section"]), ("sf_business","8"))
        entry["code"] = "sf_planning"
        with self.assertRaisesRegex(ValueError, "Invalid code edition scope"):
            validate(self.data)

    def test_duplicate_physical_location_rejected(self):
        housing = self.by_enactment[HOUSING]
        housing["headings"].insert(1,copy.deepcopy(housing["headings"][0]))
        with self.assertRaisesRegex(ValueError, "unique and ordered"):
            validate(self.data)

    def test_heading_syntax_does_not_treat_inline_citation_as_heading(self):
        self.assertEqual(HEADER.match(" 12     [SEC. 206.10. FIRST WORD").group(1), "206.10")
        self.assertIsNone(HEADER.match(" 12        Section 206.10 refines the definition."))
        self.assertIsNone(HEADER.match(" 12    under SEC. 206.10."))


if __name__ == "__main__":
    unittest.main()
