import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import coverage_cases
import provisions

class HistoricalProvisionTests(unittest.TestCase):
    def test_typography(self):
        head=provisions.markup_heading
        self.assertEqual(head("[SEC. 1.57.  ONLINE DATABASE]", "sf_admin",None),("1.57","numbered-heading"))
        self.assertEqual(head("SEC. 20.57.6A. - SPECIAL ALLOWANCES", "sf_admin",None),("20.57.6A","numbered-heading"))
        self.assertEqual(head("Sec. 3604.  IMPLEMENTATION.", "sf_health",None),("3604","numbered-heading"))
        self.assertIsNone(head("Sec. 1.1.General. Sec. 1.2.Other.", "sf_admin",None))
        self.assertIsNone(head("   2.1.  Numbered list.", "sf_building",None))

    def test_explicit_qualification(self):
        identify=provisions.classify_target
        self.assertEqual(identify(" of this Code.","sf_park"),("sf_park","same_explicit"))
        self.assertEqual(identify(" of the Housing Code.","sf_admin"),("sf_housing","municipal_explicit"))
        self.assertEqual(identify(".", "sf_housing","California Fire Code "), (None,"external"))
        self.assertEqual(identify(".", "sf_housing","Fire Code "), (None,"unknown_qualifier"))
        self.assertEqual(identify(".", "sf_housing","San Francisco Fire Code "), ("sf_fire","municipal_explicit"))
        self.assertEqual(identify(".", "sf_housing","according to "), (None,"unqualified"))

    def test_reference_outcomes_differ(self):
        by_code={"sf_park":{"5.03":["key"],"8":["before","after"]}}
        resolve=provisions.body_resolve
        self.assertEqual(resolve("5.03(A)","sf_park","municipal_explicit",by_code),("resolved",["key"]))
        self.assertEqual(resolve("8","sf_park","municipal_explicit",by_code),("ambiguous_in_snapshot",["before","after"]))
        self.assertEqual(resolve("9","sf_park","municipal_explicit",by_code),("not_found_in_parsed_snapshot",[]))
        self.assertEqual(resolve("9","sf_existingbuilding","municipal_explicit",by_code),("source_scope_not_indexed",[]))
        self.assertEqual(resolve("9",None,"external",by_code),("external_jurisdiction",[]))
        self.assertEqual(resolve("9",None,"unqualified",by_code),("ambiguous_unqualified",[]))

    def test_broken_reference_match_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            dest=Path(directory)
            for f in provisions.STORE.iterdir():shutil.copy(f,dest)
            path=dest/"references.jsonl"
            lines=path.read_text().splitlines()
            j=next(j for j,line in enumerate(lines) if '"status":"resolved"' in line)
            row=json.loads(lines[j]);row["matches"]=["no-such-provision"]
            lines[j]=provisions.dump_line(row)
            path.write_text("\n".join(lines)+"\n")
            with self.assertRaisesRegex(ValueError,"incorrect reference resolution"):
                provisions.validate(dest)

    def test_duplicate_provision_locator_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            dest=Path(directory)
            for f in provisions.STORE.iterdir():shutil.copy(f,dest)
            path=dest/"provisions.jsonl"
            lines=path.read_text().splitlines()
            row=json.loads(lines[0])
            data=path.read_bytes()+lines[0].encode()+b"\n"
            path.write_bytes(data)
            mp=dest/"manifest.json";m=json.loads(mp.read_text())
            m["headingCount"]+=1;m["headingCounts"][row["group"]]+=1;m["headingKinds"][row["kind"]]+=1
            m["derivedSha256"]["provisions.jsonl"]=hashlib.sha256(data).hexdigest()
            mp.write_text(json.dumps(m))
            with self.assertRaisesRegex(ValueError,"duplicate provision provenance key"):
                provisions.validate(dest)

    def test_mutated_raw_source_does_not_claim_pinned_edition(self):
        with tempfile.TemporaryDirectory() as directory:
            dest=Path(directory)
            for f in provisions.source_digests():
                (dest/f).write_text("not the pinned source bytes")
            with self.assertRaisesRegex(ValueError,"source bytes do not match locked commit"):
                provisions.build(dest)

    def test_manual_readback_and_current_case(self):
        coverage_cases.verify_sources(coverage_cases.case_data())

if __name__=="__main__":unittest.main()
