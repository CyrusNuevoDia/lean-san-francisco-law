"""Independent negative cases for the metadata importer and validator."""
import copy
import unittest

from tools import catalog as c


class SnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.codes, cls.board, cls.pilot = c.load_inputs()

    def test_full_display_snapshot(self):
        self.assertEqual(len(self.codes["groups"]), 19)
        self.assertEqual(len(self.codes["entries"]), 657)
        self.assertEqual(c.nav_id(self.codes["entries"][0]), "sf_charter:volume:root")
        self.assertEqual(c.nav_id(self.codes["entries"][-1]), "sf_building:aux:amendment-table")
        self.assertEqual(self.codes["entries"][248]["status"], "repealed")
        self.assertEqual(c.nav_id(self.codes["entries"][248]), "sf_business:article:12-A")

    def test_display_positions_and_ids_are_separate(self):
        self.assertIn("sf_charter:article:VIIIA", {c.nav_id(x) for x in self.codes["entries"]})
        self.assertIn("sf_charter:article:VIIIB", {c.nav_id(x) for x in self.codes["entries"]})
        self.assertIn("sf_park:article:5", {c.nav_id(x) for x in self.codes["entries"]})

    def test_duplicate_navigation_rejected(self):
        corrupt = copy.deepcopy(self.codes)
        corrupt["entries"][-1].update(corrupt["entries"][-2], position=657)
        with self.assertRaisesRegex(c.InvalidData, "duplicate identifier"):
            c.validate(corrupt, self.board, self.pilot)

    def test_duplicate_enactment_rejected(self):
        corrupt = copy.deepcopy(self.board)
        corrupt[2026]["entries"][1]["enactment"] = corrupt[2026]["entries"][0]["enactment"]
        with self.assertRaisesRegex(c.InvalidData, "duplicate identifier"):
            c.validate(self.codes, corrupt, self.pilot)

    def test_unresolved_selected_reference_rejected(self):
        corrupt = copy.deepcopy(self.pilot)
        corrupt["references"][0]["to"] = "sf_environment:99999"
        with self.assertRaisesRegex(c.InvalidData, "unresolved selected reference"):
            c.validate(self.codes, self.board, corrupt)

    def test_unresolved_parent_rejected(self):
        corrupt = copy.deepcopy(self.pilot)
        corrupt["sections"][0]["container"] = "sf_admin:chapter:99999"
        with self.assertRaisesRegex(c.InvalidData, "unknown section container"):
            c.validate(self.codes, self.board, corrupt)

    def test_claim_file_ambiguity_rejected(self):
        corrupt = copy.deepcopy(self.board)
        corrupt[2025]["entries"][0]["file"] = "250975"
        with self.assertRaisesRegex(c.InvalidData, "cannot be uniquely joined"):
            c.validate(self.codes, corrupt, self.pilot)

    def test_scope_of_board_registers(self):
        rows = {y: s["entries"] for y, s in self.board.items()}
        self.assertEqual((len(rows[2025]), len(rows[2026])), (263, 251))
        self.assertEqual(rows[2025][0]["enactment"], "0001-25")
        self.assertEqual(rows[2025][-1]["enactment"], "0263-25")
        self.assertEqual(rows[2026][0]["enactment"], "0001-26")
        self.assertEqual(rows[2026][-1]["enactment"], "0251-26")
        self.assertEqual(rows[2026][224]["file"], "260792")

    def test_compound_dates_and_supplemental_documents(self):
        row = self.board[2025]["entries"][9]
        self.assertEqual(row["effectiveAsListed"], "2/12/2025 (Section 4); 3/14/2025 (All Sections)")
        self.assertIsNone(row["effectiveDate"])
        fire = self.board[2026]["entries"][38]
        self.assertIn("o0039-26.pdf", fire["document"])
        self.assertEqual(len(fire["relatedDocuments"]), 1)
        superseding = self.board[2026]["entries"][78]
        self.assertTrue(superseding["enactmentAsListed"].startswith("0079-26 - Supersedes"))
        self.assertEqual(len(superseding["relatedDocuments"]), 4)

    def test_known_wrong_but_existing_number(self):
        rows = {o["enactment"]: o for o in self.board[2025]["entries"]}
        self.assertEqual(rows["0232-25"]["file"], "250975")
        self.assertEqual(rows["0235-25"]["file"], "251080")
        self.assertNotEqual(rows["0232-25"]["document"], rows["0235-25"]["document"])

    def test_generated_lean_is_byte_deterministic(self):
        expected = c.lean_output(self.codes, self.board, self.pilot)
        self.assertEqual(c.GENERATED.read_bytes(), expected.encode())
        self.assertEqual(expected, c.lean_output(self.codes, self.board, self.pilot))

    def test_drift_reports_changed_id_and_ignores_new_capture_time(self):
        newer = copy.deepcopy(self.board[2026])
        newer["source"]["observedAt"] = "2026-12-10"
        self.assertEqual(c.snapshot_diff(self.board[2026], newer), {"added": [], "removed": [], "changed": {}})
        newer["entries"][0].update(effectiveDate="2026-02-09", effectiveAsListed="2/9/2026")
        result = c.snapshot_diff(self.board[2026], newer)
        self.assertEqual(list(result["changed"]), ["0001-26"])
        self.assertEqual(result["changed"]["0001-26"]["effectiveDate"]["new"], "2026-02-09")


class ParserTests(unittest.TestCase):
    def test_html_state_is_not_a_record(self):
        p = c.Rows("p", "br")
        p.feed('<script>"File Number: 111111"</script><p>File Number: 251164<br>Enactment Number: 0017-26</p>')
        self.assertEqual(p.raw, [(["File Number: 251164", "Enactment Number: 0017-26"], [])])

    def test_invalid_or_qualifying_date_remains_unparsed(self):
        self.assertIsNone(c.normalize_date("2/30/2025"))
        self.assertEqual(c.normalize_date("2/8/2026"), "2026-02-08")
        self.assertIsNone(c.normalize_date("2/8/2026 (certain sections)"))

    def test_truncated_page_rejected(self):
        with self.assertRaisesRegex(c.InvalidData, "page-wide capture"):
            c.capture_board(b"<html><p>Page not found.</p></html>", 2026, "2026-12-09")


if __name__ == "__main__":
    unittest.main()
