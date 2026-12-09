import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import audit_findings as audit


class AuditFindingsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = audit.findings()

    def test_housing_ordinance_is_a_pair_conflict(self):
        result = self.report["confirmedSourceDisagreements"][0]
        self.assertEqual(result["classification"], "confirmed_source_disagreement")
        self.assertEqual((result["observed"]["publishedNumber"], result["observed"]["file"]), ("0235-25", "250975"))
        self.assertEqual((result["boardRecord"]["enactment"], result["boardRecord"]["file"]), ("0232-25", "250975"))
        self.assertEqual(result["otherOrdinance"]["file"], "251080")

    def test_family_zoning_uses_same_kind_and_region(self):
        result = self.report["confirmedSourceDisagreements"][1]
        observed = result["observed"]
        self.assertEqual((observed["enactment"], observed["file"]), ("0245-25", "250701"))
        self.assertEqual(observed["comprehensiveList"]["effectiveDate"], "2026-01-12")
        self.assertEqual(observed["comprehensiveList"]["operativeDate"], "2026-01-01")
        self.assertEqual(observed["planningReference"]["operativeDate"], "2026-01-12")
        self.assertEqual(result["signedNoncoastalClause"]["scope"], "outside_coastal_zone_permit_area")
        self.assertEqual(result["signedNoncoastalClause"]["operativeDate"], "2026-01-12")
        self.assertIsNone(result["signedCoastalClause"]["operativeDate"])

    def test_housing_date_semantics_and_current_503(self):
        dates, section = self.report["scopeAndDateChecks"]
        self.assertEqual(dates["classification"], "distinct_date_fields")
        self.assertEqual(dates["boardEffectiveDate"], "2025-12-22")
        self.assertEqual(dates["operativeClause"]["operativeDate"], "2026-01-01")
        self.assertEqual(section["classification"], "corroborated_not_a_disagreement")
        self.assertEqual((section["signedFile"], section["signedPage"]), ("260623", 2))
        self.assertEqual(section["publishedProvision"]["candidateAnchorIdentifiers"], ["H503"])

    def test_candidate_not_alias_and_tombstone_status_is_retained(self):
        potential = self.report["potentialIdentifierIssues"]
        aliases = self.report["recognizedBuildingAliases"]
        self.assertEqual(potential["classification"], "potential_citation_issue")
        self.assertEqual(aliases["classification"], "not_an_error")
        self.assertEqual(len(potential["rows"]), 14)
        self.assertEqual(len(aliases["rows"]), 325)
        key = lambda row: (row["collection"], row["anchor"])
        self.assertFalse({key(r) for r in potential["rows"]} & {key(r) for r in aliases["rows"]})
        police = next(row for row in potential["rows"]
                      if row["collection"] == "sf_police" and row["printedSection"] == "1047.17")
        self.assertEqual(police["candidateAnchorIdentifiers"], ["1074.17"])
        self.assertTrue(any(r["status"] == "deleted_as_marked" for r in potential["rows"]))

    def test_coverage_does_not_promote_bounded_capture_or_missing_blocks(self):
        coverage = self.report["coverage"]
        self.assertEqual(coverage["fullCollectionCount"], 16)
        self.assertEqual(coverage["full"]["sectionHeaders"], 10_720)
        self.assertEqual(coverage["full"]["unmarkedWithBody"], 9_614)
        self.assertEqual(coverage["full"]["unmarkedWithoutBody"], 140)
        self.assertEqual(coverage["bounded"]["sectionHeaders"], 41)
        self.assertEqual(coverage["bounded"]["unmarkedWithoutBody"], 2)
        self.assertIn("sf_planning", coverage["missingFullCollections"])

    def test_missing_receipt_and_count_tampering_are_rejected(self):
        body = audit.load(audit.BODY)
        current = audit.export()
        for mutate, message in (
            (lambda d: d["sources"].pop(), "does not cover all pinned"),
            (lambda d: d["sources"][0].update(sourceSha256="0" * 64), "receipt disagrees"),
            (lambda d: d["sources"][0].update(unmarkedWithoutBody=999999), "do not partition"),
            (lambda d: d["sources"][0].update(text="not a safe field"), "unexpected body audit fields"),
        ):
            with self.subTest(message=message):
                mutated = copy.deepcopy(body)
                mutate(mutated)
                with self.assertRaisesRegex(ValueError, message):
                    audit.checked_body(mutated, current)

    def test_report_and_json_are_reproducible(self):
        self.assertEqual(audit.REPORT.read_text(), audit.render(self.report))
        cmd = [sys.executable, str(audit.ROOT / "tools" / "audit_findings.py"), "json"]
        output = subprocess.check_output(cmd, text=True)
        self.assertEqual(output, audit.encode(self.report))
        self.assertEqual(json.loads(output), self.report)


if __name__ == "__main__":
    unittest.main()
