import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import signed

class SignedPublicationEvidence(unittest.TestCase):
    def test_source_whitelist(self):
        self.assertTrue(signed.official("https://media.api.sf.gov/documents/o0234-26.pdf"))
        self.assertFalse(signed.official("https://www.sf.gov.evil.invalid/a.pdf"))
        self.assertFalse(signed.official("https://name@www.sf.gov/a.pdf"))

    def test_preamble_does_not_count_findings(self):
        text="FILE NO. 260623  ORDINANCE NO. 234-26\n[Housing Code] NOTE: a Planning Code citation"
        self.assertEqual(signed.classify_first_page(text),("260623","0234-26",["sf_housing"]))

    def test_narrow_multisection_drafting_formula(self):
        page="  6 Section 2. Chapter 6 of the Housing Code is hereby amended by revising Sections 503 and 604,"
        got=signed.body_candidates([page,"Section 604 provides an unrelated quotation."])
        self.assertEqual([r["section"] for r in got],["503","604"])
        self.assertEqual([r["code"] for r in got],["sf_housing","sf_housing"])
        self.assertEqual([r["page"] for r in got],[1,1])

    def test_wrong_but_real_number_does_not_pass(self):
        artifact=json.loads(signed.OUT.read_text())
        good=next(r for r in artifact["entries"] if r["evidenceStatus"]=="verified_pair")
        good["firstPageHeader"]["enactment"]="0251-26" if good["enactment"]!="0251-26" else "0001-26"
        with self.assertRaisesRegex(AssertionError,"mislabeled pair"):
            signed.validate(artifact)

if __name__=="__main__":unittest.main()
