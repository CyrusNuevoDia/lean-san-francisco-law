import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from capture_exports import IGNORE, adopt, guard, read_receipts, replay


class LocalCaptureWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.addCleanup(self.t.cleanup)
        self.root = Path(self.t.name).resolve()
        subprocess.run(["git","init","-q",str(self.root)],check=True)
        (self.root/".gitignore").write_text(f"/{IGNORE}/\n")
        self.input = self.root/"official-fixture.html"
        self.input.write_text(
            '<html><head><link href="https://export.amlegal.com/media/f/sf_elections.CSS">'
            '</head><body><CodeOptions destID="rid-0-0-0-17" class="Section"></CodeOptions>'
            '<div id="rid-0-0-0-17" class="Section toc-destination rbox"><h3>SEC. 100. '
            'Text excluded from projection.</h3></div></body></html>')
        self.kw = dict(file=self.input,edition="2026 S-97",observed="2026-12-09",group="sf_elections",
            source="https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_elections/0-0-0-2",
            selection="entire_collection",expected=1)

    def test_adopt_preserves_bytes_and_receipt_and_replays(self):
        info = adopt(self.root, **self.kw)
        work, receipts = read_receipts(self.root,"2026 S-97")
        self.assertEqual(receipts,[info])
        raw = work/info["rawFile"]
        self.assertEqual(raw.read_bytes(),self.input.read_bytes())
        self.assertEqual(raw.stat().st_mode & 0o777,0o600)
        self.assertEqual(adopt(self.root, **self.kw),info)
        compiled = replay(self.root,"2026 S-97")
        self.assertEqual(len(compiled["exports"]),1)
        self.assertNotIn("Text excluded",json.dumps(compiled))
        subprocess.run(["git","-C",str(self.root),"check-ignore","--quiet",str(raw)],check=True)

    def test_partial_is_retained_but_cannot_be_promoted_to_full(self):
        self.kw["source"] = self.kw["source"].rsplit("/",1)[0] + "/0-0-0-17"
        self.kw["selection"] = "bounded_chapter"
        adopt(self.root, **self.kw)
        with self.assertRaisesRegex(ValueError,"do not count as entire"):
            replay(self.root,"2026 S-97")

    def test_auxiliary_ordinance_list_stays_out_of_whole_code_replay(self):
        adopt(self.root, **self.kw)
        item = self.root/"ordinances.html"
        item.write_text('<html><head><link href="https://export.amlegal.com/media/f/sf_ordtable.CSS">'
            '</head><body><table><tr><td>Table metadata</td></tr></table></body></html>')
        args = dict(self.kw,file=item,group="sf_ordtable",selection="auxiliary_export",expected=0,
            source="https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_ordtable/0-0-0-2")
        adopt(self.root, **args)
        _, receipts = read_receipts(self.root,"2026 S-97")
        self.assertEqual(len(receipts),2)
        self.assertEqual([x["collection"] for x in replay(self.root,"2026 S-97")["exports"]], ["sf_elections"])
        args["selection"] = "entire_collection"
        with self.assertRaisesRegex(ValueError,"official"):
            adopt(self.root, **args)

    def test_guard_rejects_unignored_or_tracked_source_paths(self):
        (self.root/".gitignore").write_text("")
        with self.assertRaisesRegex(ValueError,"not ignored"):
            adopt(self.root, **self.kw)
        (self.root/".gitignore").write_text(f"/{IGNORE}/\n")
        dst = self.root/IGNORE/"should-not-track.html"
        dst.parent.mkdir()
        dst.write_text("raw content")
        subprocess.run(["git","-C",str(self.root),"add","-f",str(dst)],check=True)
        with self.assertRaisesRegex(ValueError,"tracked"):
            guard(self.root,Path(IGNORE)/"publisher"/"test.html")

    def test_changed_retained_bytes_are_rejected(self):
        info = adopt(self.root, **self.kw)
        work, _ = read_receipts(self.root,"2026 S-97")
        (work/info["rawFile"]).write_text("unexpected replacement")
        with self.assertRaisesRegex(ValueError,"changed"):
            replay(self.root,"2026 S-97")

    def test_false_scope_source_and_digest_rejected(self):
        with self.assertRaisesRegex(ValueError,"hash"):
            adopt(self.root,**self.kw,expected_sha="0"*64)
        self.kw["source"] = self.kw["source"].replace("codelibrary.amlegal.com", "invalid.example")
        with self.assertRaisesRegex(ValueError,"official"):
            adopt(self.root, **self.kw)


if __name__ == "__main__":
    unittest.main()
