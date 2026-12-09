#!/usr/bin/env python3
"""Compile pinned local publisher markup to Git-ignored typed Lean law shards."""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import sys

from capture_exports import guard, read_receipts, shelf, write_private
from current_export import OUTPUT, RID, ROOT, SECTION_CLASSES, pointer, read_html

BODY_OUTPUT = Path(".source-captures") / "compiled-law-v1"
SHARD_LENGTH = 64
PLANNING_CHAPTER = {
    "collection": "sf_planning",
    "sourceUrl": "https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_planning/0-0-0-44218",
    "sha256": "cd8850dcc9d91aab2038541f365db26dd1941cbe552f49c8f4cbeeee0119e776",
    "sectionMarkerCount": 41,
}
CONTAINER_KINDS = {
    "code", "division", "part", "title", "subtitle", "article", "subarticle", "subart",
    "chapter", "subchapter", "appendix", "annex",
}
HISTORY_TEXT = re.compile(
    r"^\(\s*(?:(?:added|amended|repealed|renumbered|redesignated|former)(?:\s+and\s+replaced)?\s+by\b"
    r"|ord(?:inance)?\.\s+\d|\bproposition\s+[A-Z].*(?:\d{2}|\d{4}))", re.I
)
CLAUSE_LABEL = re.compile(r"^\(([A-Za-z0-9]{1,5})\)\s*")
CANONICAL_ROMAN = re.compile(r"^(?=[ivxlcdm]+$)m{0,4}(cm|cd|d?c{0,3})(xc|xl|l?x{0,3})(ix|iv|v?i{0,3})$")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def point(tx: HTMLParser) -> tuple[int, int]:
    line, col = tx.getpos()
    return line, col + 1


def classes(attrs: dict[str, str | None]) -> set[str]:
    return set((attrs.get("class") or "").lower().split())


def squish(s: str) -> str:
    # Keep nonwhitespace Unicode verbatim. No case folding or ASCII conversion of the body.
    return " ".join(s.split())


def initial_labels(text: str) -> list[str]:
    labels = []
    while (m := CLAUSE_LABEL.match(text)):
        labels.append(m[1])
        text = text[m.end():]
    return labels


@dataclass
class ClauseContext:
    path: list[str] = field(default_factory=list)

    def update(self, labels: list[str]) -> list[str]:
        """Conventional local outline labels, retained separately from observed labels."""
        if not labels:
            return self.path.copy()
        if len(labels) > 1:
            self.path = labels.copy()  # Publisher explicitly spells out the entire visible chain.
            return self.path.copy()
        label = labels[0]
        if label.isascii() and label.isdigit():
            # A numbered paragraph can occur without a surrounding (a) in some records.
            keep = self.path[:1] if self.path and re.fullmatch(r"[a-z]{1,2}", self.path[0]) else []
        elif len(label) == 1 and label.isupper():
            number = next((i for i, part in enumerate(self.path) if part.isdigit()), None)
            keep = self.path[:number + 1] if number is not None else []
        elif (CANONICAL_ROMAN.fullmatch(label) and
              any(len(part) == 1 and part.isupper() for part in self.path)):
            upper = next(i for i, part in enumerate(self.path) if len(part) == 1 and part.isupper())
            keep = self.path[:upper + 1]
        elif re.fullmatch(r"[a-z]{1,2}", label):
            keep = []
        else:
            keep = []  # Record the explicit label, not an invented parent.
        self.path = [*keep, label]
        return self.path.copy()


def cell_span(value: str | None) -> int:
    # HTML's zero is meaningful for rowspan; preserve zero rather than silently use one.
    return int(value) if value is not None and re.fullmatch(r"[0-9]{1,6}", value) else 1


@dataclass
class Table:
    rows: list[list[dict]] = field(default_factory=list)
    row: list[dict] | None = None
    cell: dict | None = None

    def end_cell(self) -> None:
        if self.cell is None:
            return
        self.cell["text"] = squish("".join(self.cell.pop("parts")))
        if self.row is None:
            self.row = []
        self.row.append(self.cell)
        self.cell = None

    def end_row(self) -> None:
        self.end_cell()
        if self.row is not None:
            self.rows.append(self.row)
            self.row = None


@dataclass
class Block:
    div_depth: int
    location: tuple[int, int]
    record: str | None
    heading: bool
    cls: set[str]
    parts: list[str] = field(default_factory=list)
    completed_tables: list[list[list[dict]]] = field(default_factory=list)
    open_tables: list[Table] = field(default_factory=list)
    has_editorial: bool = False
    has_history: bool = False
    has_subheading: bool = False
    has_tombstone: bool = False

    def data(self, text: str) -> None:
        self.parts.append(text)
        for t in self.open_tables:
            if t.cell is not None:
                t.cell["parts"].append(text)

    def end_table(self) -> None:
        if self.open_tables:
            t = self.open_tables.pop()
            t.end_row()
            self.completed_tables.append(t.rows)

    def finish(self, clauses: ClauseContext) -> dict | None:
        while self.open_tables:
            self.end_table()
        content = squish("".join(self.parts))
        if not content and not self.completed_tables:
            return None
        kind = ("history" if self.has_history or HISTORY_TEXT.match(content) else
                "editorialNote" if self.has_editorial else
                "markedTombstone" if self.has_tombstone else
                "table" if self.completed_tables else
                "subheading" if self.has_subheading else
                "paragraph" if "normal-level" in self.cls or "rbox" in self.cls else "other")
        labels = [] if kind in {"history", "editorialNote", "markedTombstone"} else initial_labels(content)
        context = clauses.path.copy() if kind in {"history", "editorialNote", "markedTombstone"} else clauses.update(labels)
        return {"kind": kind, "recordId": self.record, "point": self.location, "text": content,
                "printedLabels": labels, "clausePath": context, "tables": self.completed_tables}


@dataclass
class Section:
    anchor: str
    div_depth: int
    depth: int | None
    parents: list[dict]
    heading: str | None = None
    heading_point: tuple[int, int] | None = None
    orphan_text: list[str] = field(default_factory=list)
    orphan_point: tuple[int, int] | None = None

    def flush_orphan(self):
        value = squish("".join(self.orphan_text))
        if value:
            self.blocks.append({"kind": "other", "recordId": None, "point": self.orphan_point,
                                "text": value, "printedLabels": [], "clausePath": [], "tables": []})
        self.orphan_text.clear()
        self.orphan_point = None

    blocks: list[dict] = field(default_factory=list)
    clauses: ClauseContext = field(default_factory=ClauseContext)


@dataclass
class Container:
    div_depth: int
    publisher_depth: int
    record: str
    location: tuple[int, int]
    kind: str
    parts: list[str] = field(default_factory=list)


class LawBodyHTML(HTMLParser):
    """Associate body records only within the wrapper that owns a Section marker."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.divs: list[dict] = []
        self.logical_parents: list[dict] = []
        self.section: Section | None = None
        self.block: Block | None = None
        self.container: Container | None = None
        self.skip: list[str] = []
        self.completed: dict[str, Section] = {}

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cl = classes(a)
        if tag in {"annotationdrawer", "script", "style", "template"}:
            self.skip.append(tag)
            return
        if self.skip:
            return
        if tag == "span" and self.divs and re.fullmatch(r"[0-9]{1,2}", a.get("depth") or ""):
            self.divs[-1]["logical_depth"] = int(a["depth"])
        if tag == "codeoptions" and SECTION_CLASSES & cl:
            anchor = a.get("destid") or ""
            if not self.divs or self.section is not None or not RID.fullmatch(anchor) or anchor in self.completed:
                raise ValueError("invalid or nested section wrapper in local publisher export")
            level = self.divs[-1].get("logical_depth")
            parents = [p for p in self.logical_parents if level is not None and p["depth"] < level]
            if level is not None:
                self.logical_parents = parents.copy()
            self.section = Section(anchor, len(self.divs), level, parents)
        if tag == "div":
            old_parent = self.divs[-1] if self.divs else {}
            self.divs.append({"classes": cl})
            d = len(self.divs)
            record = a.get("id") or ""
            record = record if RID.fullmatch(record) else None
            if self.section is not None and d == self.section.div_depth + 1:
                if self.block is not None:
                    raise ValueError("overlapping publisher body records")
                self.section.flush_orphan()
                heading = record == self.section.anchor
                if heading and (not SECTION_CLASSES & cl or not {"toc-destination", "rbox"} <= cl or
                                self.section.heading is not None):
                    raise ValueError("section destination does not verify against its owner")
                self.block = Block(d, point(self), record, heading, cl)
            kinds = sorted({
                name.removeprefix("level-") for name in cl
                if name.removeprefix("level-") in CONTAINER_KINDS
            })
            if (self.section is None and self.container is None and "rbox" in cl and record
                and kinds and old_parent.get("logical_depth") is not None):
                self.container = Container(d, old_parent["logical_depth"], record, point(self), kinds[0])
        if self.block is not None:
            block = self.block
            block.has_history |= bool(cl & {"history", "section-history"})
            block.has_editorial |= bool(cl & {"ednote", "editorialnote", "editorial-note", "ed-note"})
            block.has_tombstone |= bool(cl & {"section-deleted", "chapter-deleted", "article-deleted", "section-reserved"})
            block.has_subheading |= bool(cl & {"subsection", "level-subsection", "subheading"})
            if tag in {"br", "p", "div", "li", "td", "th"}:
                block.data(" ")
            if tag == "table":
                block.open_tables.append(Table())
            elif block.open_tables:
                table = block.open_tables[-1]
                if tag == "tr":
                    table.end_row()
                    table.row = []
                elif tag in {"td", "th"}:
                    table.end_cell()
                    table.cell = {"parts": [], "header": tag == "th",
                                  "rowSpan": cell_span(a.get("rowspan")),
                                  "columnSpan": cell_span(a.get("colspan"))}

    def handle_data(self, data):
        if self.skip:
            return
        if self.block is not None:
            self.block.data(data)
        elif self.section is not None and data.strip():
            if self.section.orphan_point is None:
                self.section.orphan_point = point(self)
            self.section.orphan_text.append(data)
        if self.container is not None:
            self.container.parts.append(data)

    def handle_endtag(self, tag):
        if self.skip:
            if self.skip[-1] == tag:
                self.skip.pop()
            return
        if self.block is not None:
            block = self.block
            if tag in {"p", "div", "li", "td", "th"}:
                block.data(" ")
            if tag == "table":
                block.end_table()
            elif block.open_tables:
                table = block.open_tables[-1]
                if tag in {"td", "th"}:
                    table.end_cell()
                elif tag == "tr":
                    table.end_row()
        if tag != "div":
            return
        d = len(self.divs)
        if not d:
            raise ValueError("unbalanced publisher div markers")
        if self.block is not None and self.block.div_depth == d:
            block = self.block
            self.block = None
            sec = self.section
            if block.heading:
                sec.heading = squish("".join(block.parts))
                sec.heading_point = block.location
            else:
                finished = block.finish(sec.clauses)
                if finished is not None:
                    sec.blocks.append(finished)
        if self.section is not None and self.section.div_depth == d:
            sec = self.section
            sec.flush_orphan()
            if sec.heading is None or sec.heading_point is None:
                raise ValueError(f"unverified body wrapper for section {sec.anchor}")
            self.completed[sec.anchor] = sec
            self.section = None
        if self.container is not None and self.container.div_depth == d:
            c = self.container
            self.container = None
            title = squish("".join(c.parts))
            if title:
                self.logical_parents = [p for p in self.logical_parents if p["depth"] < c.publisher_depth]
                self.logical_parents.append({
                    "recordId": c.record, "depth": c.publisher_depth, "kind": c.kind,
                    "title": title, "point": c.location,
                })
        self.divs.pop()


def body_sections(raw: bytes, rows: list[dict]) -> list[dict]:
    parser = LawBodyHTML()
    parser.feed(raw.decode("utf-8-sig"))
    parser.close()
    if parser.section is not None or parser.divs or parser.skip:
        raise ValueError("publisher export ended inside an open HTML wrapper")
    keys = [r["anchor"] for r in rows]
    if len(set(keys)) != len(keys) or set(keys) != set(parser.completed):
        raise ValueError("captured section wrappers do not equal the pinned section ledger")
    result = []
    for row in rows:
        section = parser.completed[row["anchor"]]
        if section.heading_point != (row["htmlLine"], row["htmlColumn"]):
            raise ValueError(f"body heading location diverged from pinned ledger: {section.anchor}")
        result.append({
            "anchor": section.anchor, "subcode": row.get("buildingCodeScope"), "printedIdentifier": row["printedSection"],
            "alternateIdentifiers": row.get("candidateAnchorIdentifiers", []),
            "identifierEvidence": row["identifierEvidence"], "status": row["status"],
            "publisherUrl": row["url"], "point": section.heading_point, "heading": section.heading,
            "containers": section.parents, "blocks": section.blocks,
        })
    return result


def verified_inputs(include_bounded: bool, only: str | None = None):
    snapshot = json.loads(OUTPUT.read_text())
    edition = snapshot["edition"]
    shelf_path, receipts = read_receipts(ROOT, edition)
    expected = [(source, source["rows"]) for source in snapshot["exports"]]
    if include_bounded:
        expected.append((dict(PLANNING_CHAPTER, selection="bounded_chapter"), None))
    for source, rows in expected:
        if only is not None and only != source["collection"]:
            continue
        match = [r for r in receipts if all(r[k] == source[k] for k in
                 ("collection", "sourceUrl", "selection", "sha256", "sectionMarkerCount"))]
        if len(match) != 1:
            raise ValueError(f"exact pinned source receipt missing or ambiguous: {source['collection']}")
        receipt = match[0]
        raw = (shelf_path / receipt["rawFile"]).read_bytes()
        if sha(raw) != receipt["sha256"] or len(raw) != receipt["bytes"]:
            raise ValueError(f"source changed after receipt verification: {source['collection']}")
        if rows is None:
            parsed = read_html(raw)
            if parsed.styles != {source["collection"]} or len(parsed.sections) != source["sectionMarkerCount"]:
                raise ValueError("bounded Planning capture has incompatible section structure")
            rows = [dict(row, url=pointer(source["collection"], row["anchor"])) for row in parsed.sections]
        yield receipt, body_sections(raw, rows)


def lean_string(value: str) -> str:
    # Do not interpolate HTML or JSON syntax into Lean. Keep Unicode text and explicitly quote controls.
    chars = {"\\": "\\\\", '"': '\\"', "\n": "\\n", "\r": "\\r", "\t": "\\t"}
    return '"' + "".join(chars.get(c, f"\\x{ord(c):02x}" if ord(c) < 32 or ord(c) == 127 else c)
                         for c in value) + '"'


def list_terms(values, render) -> str:
    # Lean list notation expands linearly. The largest official tables need shallow terms.
    if len(values) > 32:
        m = len(values) // 2
        return f"(List.append {list_terms(values[:m], render)} {list_terms(values[m:], render)})"
    return "[" + ", ".join(render(value) for value in values) + "]"


def opt(value) -> str:
    return "none" if value is None else "(some " + lean_string(value) + ")"


def term_point(p) -> str:
    return f"⟨{p[0]}, {p[1]}⟩"


def term_cell(cell) -> str:
    return (f"⟨{lean_string(cell['text'])}, {str(cell['header']).lower()}, "
            f"{cell['rowSpan']}, {cell['columnSpan']}⟩")


def term_block(block, tables_override: str | None = None) -> str:
    return (f"⟨.{block['kind']}, {opt(block['recordId'])}, {term_point(block['point'])}, "
            f"{lean_string(block['text'])}, {list_terms(block['printedLabels'], lean_string)}, "
            f"{list_terms(block['clausePath'], lean_string)}, "
            f"{tables_override if tables_override is not None else list_terms(block['tables'], term_table)}⟩")


def term_table(table) -> str:
    return list_terms(table, lambda row: list_terms(row, term_cell))


def term_container(p) -> str:
    return (f"⟨{lean_string(p['recordId'])}, {p['depth']}, {lean_string(p['kind'])}, {lean_string(p['title'])}, "
            f"{term_point(p['point'])}⟩")


STATUS = {"unmarked": "unmarked", "deleted_as_marked": "deletedAsMarked",
          "reserved_as_marked": "reservedAsMarked", "ordinance_list": "ordinanceList"}


def term_section(sec, blocks_override: str | None = None) -> str:
    return (f"⟨{lean_string(sec['anchor'])}, {opt(sec['subcode'])}, {opt(sec['printedIdentifier'])}, "
            f"{list_terms(sec['alternateIdentifiers'], lean_string)}, {lean_string(sec['identifierEvidence'])}, "
            f".{STATUS[sec['status']]}, {lean_string(sec['publisherUrl'])}, {term_point(sec['point'])}, "
            f"{lean_string(sec['heading'])}, {list_terms(sec['containers'], term_container)},\n"
            f"     {blocks_override if blocks_override is not None else list_terms(sec['blocks'], term_block)}⟩")


def section_declarations(name: str, section) -> str:
    term = term_section(section)
    if len(term) <= 16000:
        return f"def {name} : CompiledSection := {term}\n"
    # Shape pathological documents into independent definitions. A single code section
    # can contain dozens of tables with hundreds of rows, beyond Lean's term depth.
    declarations = []
    block_names = []
    for i, block in enumerate(section["blocks"]):
        block_name = f"{name}_block_{i}"
        block_names.append(block_name)
        block_term = term_block(block)
        if len(block_term) > 12000 and block["tables"]:
            table_names = []
            for j, table in enumerate(block["tables"]):
                table_name = f"{block_name}_table_{j}"
                table_names.append(table_name)
                chunks = []
                for start in range(0, len(table), 16):
                    chunk = f"{table_name}_chunk_{start // 16}"
                    chunks.append(chunk)
                    declarations.append(f"private def {chunk} : List (List BodyCell) := "
                                        f"{term_table(table[start:start+16])}\n")
                declarations.append(f"private def {table_name} : List (List BodyCell) := "
                                    f"List.flatten {list_terms(chunks, str)}\n")
            block_term = term_block(block, list_terms(table_names, str))
        declarations.append(f"private def {block_name} : LawBlock := {block_term}\n")
    declarations.append(f"def {name} : CompiledSection := {term_section(section, list_terms(block_names, str))}\n")
    return "".join(declarations)


def term_shard(receipt, records, name: str) -> bytes:
    fields = [lean_string(receipt[k]) for k in ("edition", "collection", "sourceUrl", "observedAt", "sha256")]
    fields.append(str(receipt["selection"] == "bounded_chapter").lower())
    src = "⟨" + ", ".join(fields) + "⟩"
    def_names = [f"{name}_section_{i + 1:03}" for i in range(len(records))]
    declarations = "".join(section_declarations(n, r)
                           for n, r in zip(def_names, records))
    sections = list_terms(def_names, str)
    corpus_probe = ""
    if receipt["collection"] == "sf_elections" and any(r["anchor"] == "rid-0-0-0-202" for r in records):
        # This checks that the named clause paths and numeric evidence survived compilation.
        # The public DigestRule file separately specifies the interpretation.
        corpus_probe = (
            f'example : ({name}.sections.any (fun provision => provision.anchor == "rid-0-0-0-202" &&\n'
            '  (provision.atClause ["b"]).any (fun block => block.hasWord "300") &&\n'
            '  (provision.atClause ["d"]).any (fun block => block.hasWord "85"))) = true := by decide\n'
        )
    return ("import SanFranciscoLaw.LawBody\n\nopen SanFranciscoLaw\n"
            "namespace SanFranciscoLaw.CapturedLaw\n"
            "set_option maxRecDepth 16384\nset_option maxHeartbeats 0\n\n"
            f"{declarations}\ndef {name} : LawShard := ⟨{src}, {sections}⟩\n"
            f"example : {name}.sections.length = {len(records)} := by decide\n"
            f"{corpus_probe}end SanFranciscoLaw.CapturedLaw\n").encode()


def manifest_stats(records) -> dict:
    types = Counter(b["kind"] for r in records for b in r["blocks"])
    eligible = [r for r in records if r["status"] == "unmarked"]
    actual_body = [
        r for r in eligible if any(b["kind"] in {"paragraph", "table", "subheading"} and
                                    (b["text"] or b["tables"]) for b in r["blocks"])
    ]
    return {"sectionHeaders": len(records), "unmarkedWithBody": len(actual_body),
            "unmarkedWithoutBody": len(eligible) - len(actual_body),
            "markedNonBodyHeaders": len(records) - len(eligible),
            "blockKinds": dict(sorted(types.items()))}


def output_path(include_bounded: bool) -> Path:
    source_set = "with-planning-article-1-7" if include_bounded else "whole-collections"
    return BODY_OUTPUT / shelf(json.loads(OUTPUT.read_text())["edition"]).name / source_set


def generate(include_bounded: bool) -> tuple[Path, dict]:
    relative = output_path(include_bounded)
    destination = guard(ROOT, relative)
    entries = []
    for receipt, sections in verified_inputs(include_bounded):
        collection = receipt["collection"]
        files = []
        for offset in range(0, len(sections), SHARD_LENGTH):
            name = f"{collection}_{offset // SHARD_LENGTH + 1:03}"
            data = term_shard(receipt, sections[offset:offset + SHARD_LENGTH], name)
            path = name + ".lean"
            write_private(guard(ROOT, relative / path), data)
            files.append({"path": path, "sha256": sha(data)})
        entries.append({"collection": collection, "selection": receipt["selection"],
                        "sourceSha256": receipt["sha256"], **manifest_stats(sections), "shards": files})
    manifest = {"schema": 1, "sources": entries, "generatedTextIsLocalOnly": True}
    manifest_bytes = (json.dumps(manifest,sort_keys=True,indent=2)+"\n").encode()
    write_private(guard(ROOT, relative / "manifest.json"), manifest_bytes)
    return destination, manifest


def inspect(group: str, key: str, include_bounded: bool, show_text: bool):
    seen = []
    for receipt, records in verified_inputs(include_bounded, only=group):
        for i, r in enumerate(records):
            if key not in {r["anchor"], r["printedIdentifier"], *r["alternateIdentifiers"]}:
                continue
            module = f"{group}_{i // SHARD_LENGTH + 1:03}"
            blocks = [{
                **{k: b[k] for k in ("kind", "recordId", "point", "printedLabels", "clausePath")},
                "textBytes": len(b["text"].encode()), "textSha256": sha(b["text"].encode()),
                "tableRows": [len(t) for t in b["tables"]],
                **({"text": b["text"], "tables": b["tables"]} if show_text else {}),
            } for b in r["blocks"]]
            seen.append({
                "collection": group, "edition": receipt["edition"], "selection": receipt["selection"],
                "sourceSha256": receipt["sha256"], "localSource": str(output_path(include_bounded) / (module + ".lean")),
                "leanModule": module, "leanTerm": "SanFranciscoLaw.CapturedLaw." + module,
                **{k: r[k] for k in ("anchor", "subcode", "printedIdentifier", "alternateIdentifiers", "status", "publisherUrl", "point")},
                "blocks": blocks,
                **({"heading": r["heading"]} if show_text else {}),
            })
    if not seen:
        raise ValueError("no exact matching section in the selected pinned local collection")
    return seen


def check_lean(destination: Path, manifest: dict, jobs: int) -> int:
    # The private source files are not Lake inputs for the public build.
    subprocess.run(["lake", "build", "SanFranciscoLaw.LawBody"], cwd=ROOT, check=True)
    files = [entry for source in manifest["sources"] for entry in source["shards"]]
    def check(entry):
        relative = destination.relative_to(ROOT)
        f = guard(ROOT, relative / entry["path"])
        if sha(f.read_bytes()) != entry["sha256"]:
            raise ValueError(f"generated shard changed: {f.name}")
        # An .olean also lets readers import this compiled law term into their own local Lean program.
        binary = guard(ROOT, relative / (f.stem + ".olean"))
        result = subprocess.run(["lake", "env", "lean", "--root=" + str(destination),
                                 "-o", str(binary), str(f)], cwd=ROOT,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
        if result.returncode:
            # Lean often prints the offending source line. Exports stay local even in CI logs.
            diagnostics = re.findall(rb":(\d+):(\d+): error:",result.stdout)
            loc = f":{diagnostics[0][0].decode()}:{diagnostics[0][1].decode()}" if diagnostics else ""
            raise ValueError(f"Lean rejected {f.name}{loc} (excerpt withheld to avoid exposing publisher text)")
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(check, files))
    return len(files)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation", choices=["generate", "check", "stats", "inspect"])
    p.add_argument("collection", nargs="?")
    p.add_argument("section", nargs="?")
    p.add_argument("--show-local-text", action="store_true",
                   help="inspect only: show publisher prose locally (never for public logs)")
    p.add_argument("--include-planning-article-1-7", action="store_true",
                   help="compile this pinned Planning chapter separately as a bounded source")
    p.add_argument("--jobs", type=int, default=4, choices=range(1,9))
    args = p.parse_args()
    try:
        if args.operation == "inspect":
            if not (args.collection and args.section):
                p.error("inspect requires collection and section")
            print(json.dumps(inspect(args.collection, args.section, args.include_planning_article_1_7,
                                     args.show_local_text), sort_keys=True, indent=2))
            return 0
        if args.collection or args.section or args.show_local_text:
            p.error("collection, section, and --show-local-text require inspect")
        if args.operation == "stats":
            for receipt, records in verified_inputs(args.include_planning_article_1_7):
                print(json.dumps({"collection": receipt["collection"], "selection": receipt["selection"],
                                  **manifest_stats(records)}, sort_keys=True))
        else:
            destination, manifest = generate(args.include_planning_article_1_7)
            print(f"Local Git-ignored modules: {destination.relative_to(ROOT)}")
            if args.operation == "check":
                n = check_lean(destination, manifest, args.jobs)
                print(f"PASS: Lean checked {n} local typed law shards.")
        return 0
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        print(f"Law compilation refused: {e}",file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
