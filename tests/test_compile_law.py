from __future__ import annotations

import json
from pathlib import Path
import sys
from unittest import TestCase, mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import compile_law as law
import current_export as source


def wrapper(number: int, record: int, body: str, printed: str | None = None) -> str:
    value = printed or str(number)
    return (f'<div><span depth="3"></span><CodeOptions destID="rid-0-0-0-{record}" class="Section"></CodeOptions>'
            f'<div id="rid-0-0-0-{record}" class="Section toc-destination rbox">'
            f'<h3><a id="JD_{value}" title="{value}"></a>SEC. {value}. EXAMPLE.</h3></div>{body}</div>')


def para(record: int, text: str) -> str:
    return f'<div class="rbox Normal-Level" id="rid-0-0-0-{record}"><div>{text}</div></div>'


def fixture() -> bytes:
    return ("<html><head></head><body>"
            '<div><span depth="2"></span><div id="rid-0-0-0-7" class="rbox Article">Test article</div></div>'
            + wrapper(1, 101, para(102, "(a) Fictional <b>widgets</b> &amp; parts") +
                      para(103, "(1) Count four.") + para(104, "A second sentence in the same clause.") +
                      para(105, "(A) First label.") + para(106, "(i) Internal item.") +
                      para(107, "(b) Second top-level clause.") +
                      para(108, '<div class="History">(Added by Ord. 123-45)</div>') +
                      para(109, '<div class="EdNote">Fictional note</div>') +
                      para(110, '<div class="Section-Deleted">Fictional removed heading</div>') +
                      para(111, '<table><tr><th colspan="2">Header</th></tr><tr>'
                                '<td rowspan="2">A</td><td>B</td></tr><tr><td>C</td></tr></table>') +
                      '<span>Loose text boundary</span>')
            + '<div class="footer">NOT PART OF ANY SECTION</div>'
            + wrapper(2, 201, para(202, "(1) Another section.")) + '</body></html>').encode()


def index_rows(raw: bytes) -> list[dict]:
    return [dict(r, url=source.pointer("sf_elections", r["anchor"])) for r in source.read_html(raw).sections]


class CompileLawTests(TestCase):
    def test_payload_scope_history_editorial_and_tombstones(self):
        raw = fixture()
        first, second = law.body_sections(raw, index_rows(raw))
        self.assertEqual(first["heading"], "SEC. 1. EXAMPLE.")
        self.assertEqual(first["blocks"][0]["text"], "(a) Fictional widgets & parts")
        self.assertEqual([b["kind"] for b in first["blocks"][-5:]],
                         ["history", "editorialNote", "markedTombstone", "table", "other"])
        self.assertEqual(first["blocks"][-1]["text"], "Loose text boundary")
        self.assertEqual(second["blocks"][0]["text"], "(1) Another section.")
        self.assertNotIn("NOT PART", str(first) + str(second))
        self.assertEqual(first["containers"][0]["recordId"], "rid-0-0-0-7")
        self.assertEqual(second["containers"], first["containers"])

    def test_paths_and_structured_table(self):
        raw = fixture()
        first, second = law.body_sections(raw, index_rows(raw))
        self.assertEqual([b["clausePath"] for b in first["blocks"][:6]],
                         [["a"], ["a","1"], ["a","1"], ["a","1","A"], ["a","1","A","i"], ["b"]])
        self.assertEqual(first["blocks"][2]["printedLabels"], [])
        self.assertEqual(second["blocks"][0]["clausePath"], ["1"])
        table = first["blocks"][-2]["tables"][0]
        self.assertEqual(table[0], [
            {"text": "Header", "header": True, "rowSpan": 1, "columnSpan": 2}
        ])
        self.assertEqual(table[1][0]["rowSpan"], 2)
        self.assertEqual(table[2][0]["text"], "C")

    def test_pins_location_and_exact_section_universe(self):
        raw = fixture()
        rows = index_rows(raw)
        with self.assertRaisesRegex(ValueError, "do not equal the pinned"):
            law.body_sections(raw, rows[:-1])
        rows[0]["htmlColumn"] += 1
        with self.assertRaisesRegex(ValueError, "location diverged"):
            law.body_sections(raw, rows)

    def test_rejects_heading_stolen_by_another_wrapper(self):
        raw = fixture()
        rows = index_rows(raw)
        moved = raw.replace(b'id="rid-0-0-0-101"', b'id="rid-0-0-0-901"')
        with self.assertRaisesRegex(ValueError, "unverified body wrapper"):
            law.body_sections(moved, rows)

    def test_missing_pinned_source_digest_refused_even_if_group_matches(self):
        first = json.loads(law.OUTPUT.read_text())["exports"][0]
        tampered = {**first, "sha256": "0" * 64}
        with mock.patch.object(law, "read_receipts", return_value=(Path("/unused"), [tampered])):
            with self.assertRaisesRegex(ValueError, "exact pinned source receipt"):
                list(law.verified_inputs(False, only=first["collection"]))

    def test_independent_raw_read_digest_rechecked(self):
        first = json.loads(law.OUTPUT.read_text())["exports"][0]
        info = {**first, "rawFile": "changed.html"}
        with mock.patch.object(law, "read_receipts", return_value=(Path("/unused"), [info])):
            with mock.patch.object(Path, "read_bytes", return_value=b"changed"):
                with self.assertRaisesRegex(ValueError, "source changed"):
                    list(law.verified_inputs(False, only=first["collection"]))

    def test_deterministic_safe_lean_render(self):
        raw = fixture()
        rows = law.body_sections(raw, index_rows(raw))
        rows[0]["blocks"][0]["text"] = 'Closing " -- not a Lean comment \\ unicode é'
        receipt = {"edition": "Fixture", "collection": "sf_elections", "sourceUrl": "https://example.com/",
                   "observedAt": "2026-01-01", "sha256": law.sha(raw), "selection": "bounded_chapter"}
        emitted = law.term_shard(receipt, rows, "test_fixture")
        self.assertEqual(emitted, law.term_shard(receipt, rows, "test_fixture"))
        self.assertIn(law.lean_string(rows[0]["blocks"][0]["text"]).encode(), emitted)
        self.assertIn(b"def test_fixture : LawShard", emitted)
        self.assertIn(b"sections.length = 2 := by decide", emitted)

    def test_large_tables_use_bounded_chunks_without_discarding_cells(self):
        raw = fixture()
        rows = law.body_sections(raw, index_rows(raw))
        section = rows[0]
        table = section["blocks"][-2]["tables"][0]
        table[:] = [[{"text": f"marker-{i:04}-" + "x" * 110, "header": False,
                     "rowSpan": 1, "columnSpan": 1}] for i in range(235)]
        emitted = law.section_declarations("huge_fixture", section)
        self.assertIn("private def huge_fixture_block_", emitted)
        self.assertIn("List.flatten", emitted)
        positions = []
        for i in range(235):
            token = f"marker-{i:04}-"
            self.assertEqual(emitted.count(token), 1)
            positions.append(emitted.index(token))
        self.assertEqual(positions, sorted(positions))

    def test_auxiliary_capture_not_included_in_compilation_scope(self):
        expected = json.loads(law.OUTPUT.read_text())["exports"]
        self.assertEqual(len(expected), 16)
        self.assertEqual(sum(r["sectionMarkerCount"] for r in expected), 10720)
        self.assertNotIn("sf_ordtable", {r["collection"] for r in expected})
        self.assertEqual(law.PLANNING_CHAPTER["sectionMarkerCount"], 41)
        self.assertNotEqual(law.output_path(False), law.output_path(True))
