import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from current_export import capture, namespace_alias, pointer, read_html, validate


def row(n="17", section="100", status=""):
    return (f'<CodeOptions destID="rid-0-0-0-{n}" class="Section"></CodeOptions>'
            f'<div id="rid-0-0-0-{n}" class="Section toc-destination rbox">'
            f'<h3 class="{status}"><a id="JD_{section}" title="{section}"></a> SEC. {section}. '
            'A title deliberately excluded.</h3></div>')


def document(items, collection="sf_elections"):
    return (
        f'<html><head><link href="https://export.amlegal.com/media/abc/{collection}.CSS">'
        f'</head><body><div>{items}</div></body></html>'
    ).encode()


def receipt(count=1, collection="sf_elections"):
    return {"edition": "2026 S-97", "observedAt": "2026-12-09", "exports": [
        {"collection": collection, "input": "test.html", "selection": "entire_collection",
         "expectedSectionMarkers": count}]}


class CurrentExportTests(unittest.TestCase):
    def capture_input(self, raw, meta):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "test.html").write_bytes(raw)
            return capture(t, meta)

    def test_physical_locator_and_text_not_exported(self):
        data = self.capture_input(document(row()), receipt())
        hit = data["exports"][0]["rows"][0]
        self.assertEqual(hit["printedSection"], "100")
        self.assertIn("/sf_elections/0-0-0-17", hit["url"])
        self.assertNotIn("A title deliberately excluded", json.dumps(data))
        self.assertEqual(len(data["missingCollections"]), 18)
        self.assertGreater(hit["htmlColumn"], 1)

    def test_repeated_printed_number_stays_separate(self):
        data = self.capture_input(document(row("17") + row("18")), receipt(2))
        numbers = [x["printedSection"] for x in data["exports"][0]["rows"]]
        self.assertEqual(numbers, ["100", "100"])

    def test_deleted_flag_is_not_unmarked(self):
        parsed = read_html(document(row(status="Section-Deleted")))
        self.assertEqual(parsed.sections[0]["status"], "deleted_as_marked")

    def test_numbers_inside_body_are_not_heading_identifiers(self):
        item = row().replace("SEC. 100. A title deliberately excluded.", "A heading").replace(
            'title="100"', 'title="An appendix"').replace("</h3>", "</h3><p>SEC. 999.</p>")
        self.assertIsNone(read_html(document(item)).sections[0]["printedSection"])

    def test_long_section_label_does_not_become_part_of_number(self):
        source = document(row(section="101").replace("SEC. 101.","SECTION 101"))
        row_data = self.capture_input(source,receipt())["exports"][0]["rows"][0]
        self.assertEqual(row_data["printedSection"],"101")
        self.assertEqual(row_data["identifierEvidence"],"printed_heading")

    def test_publisher_level_section_h4_is_distinct_from_subsection(self):
        def level(markup, kind):
            return markup.replace('class="Section toc-',f'class="{kind} toc-').replace('class="Section"',f'class="{kind}"')
        heading = level(row(status="Section-Deleted"),"level-Section").replace("h3","h4")
        subsection = level(row("18"),"level-SubSection")
        data = self.capture_input(document(heading + subsection), receipt())
        self.assertEqual(data["exports"][0]["sectionMarkerCount"],1)
        self.assertEqual(data["exports"][0]["rows"][0]["status"],"deleted_as_marked")

    def test_building_subcode_namespace_does_not_mask_other_discrepancies(self):
        self.assertTrue(namespace_alias("bic:building","101A","B101A"))
        self.assertTrue(namespace_alias("bic:plumbing","101.0","P101"))
        self.assertFalse(namespace_alias("bic:housing","101","B101"))
        self.assertFalse(namespace_alias("bic:green-building","5.101","G5.106"))
        self.assertFalse(namespace_alias("sf_police","1047.17","1074.17"))

    def test_disputed_heading_keeps_both_identifiers(self):
        item = row().replace('title="100"', 'title="101"')
        data = self.capture_input(document(item), receipt())
        hit = data["exports"][0]["rows"][0]
        self.assertEqual(hit["printedSection"],"100")
        self.assertEqual(hit["candidateAnchorIdentifiers"],["101"])
        self.assertEqual(hit["identifierEvidence"],"heading_and_anchor_disagree")
        del hit["candidateAnchorIdentifiers"]
        with self.assertRaisesRegex(ValueError, "retain"):
            validate(data)

    def test_unknown_collection_css_and_duplicate_coverage_refused(self):
        with self.assertRaisesRegex(ValueError, "ownership"):
            self.capture_input(document(row(), "sf_charter"), receipt())
        data = self.capture_input(document(row()), receipt())
        data["exports"].append(data["exports"][0])
        with self.assertRaisesRegex(ValueError, "repeated"):
            validate(data)

    def test_partial_document_or_missing_destination_refused(self):
        with self.assertRaisesRegex(ValueError, "partial"):
            read_html(document(row()).split(b"</body>")[0])
        with self.assertRaisesRegex(ValueError, "disagree"):
            read_html(document('<CodeOptions destID="rid-0-0-0-17" class="Section"></CodeOptions>'))

    def test_truncated_matching_set_refused_against_receipt(self):
        with self.assertRaisesRegex(ValueError, "intake evidence"):
            self.capture_input(document(row()), receipt(2))

    def test_duplicate_destination_refused(self):
        with self.assertRaisesRegex(ValueError, "repeated"):
            read_html(document(row() + row()))

    def test_bundle_requires_each_root_identity_and_keeps_shared_ids_scoped(self):
        one = '<div class="rbox Article" id="rid-0-0-0-2">MUNICIPAL ELECTIONS CODE</div>'
        two = '<div class="rbox Article" id="rid-0-0-0-2">ADMINISTRATIVE CODE</div>'
        source = (f'<html><head><link href="https://export.amlegal.com/media/a/sf_admin.CSS">'
                  '<link href="https://export.amlegal.com/media/b/sf_elections.CSS">'
                  f'</head><body><div>{one}{row()}{two}{row(section="2.1")}</div></body></html>')
        meta = receipt()
        meta["exports"].extend(receipt(collection="sf_admin")["exports"])
        data = self.capture_input(source.encode(), meta)
        first, second = data["exports"]
        self.assertEqual((first["collection"], second["collection"]), ("sf_admin", "sf_elections"))
        self.assertEqual((first["rows"][0]["printedSection"], second["rows"][0]["printedSection"]), ("2.1", "100"))
        self.assertEqual(first["sha256"], second["sha256"])
        with self.assertRaisesRegex(ValueError, "boundary"):
            self.capture_input(source.replace("ADMINISTRATIVE CODE", "SOMETHING ELSE").encode(), meta)

    def test_nonofficial_navigation_path_refused(self):
        with self.assertRaisesRegex(ValueError, "invalid"):
            pointer("not_a_collection", "rid-0-0-0-17")
        data = self.capture_input(document(row()), receipt())
        data["exports"][0]["rows"][0]["url"] = "https://example.invalid/not-the-source"
        with self.assertRaisesRegex(ValueError, "misattributed"):
            validate(data)


if __name__ == "__main__":
    unittest.main()
