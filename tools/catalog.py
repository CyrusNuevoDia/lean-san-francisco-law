#!/usr/bin/env python3
"""Validate, regenerate and diff a bounded official-source SF law snapshot."""
import argparse
import hashlib
from html.parser import HTMLParser
import json
from datetime import date
from pathlib import Path
import re
import sys
from urllib.parse import urljoin, urlparse

ROOT = Path(__file__).resolve().parents[1]
SNAPS = ROOT / "data" / "snapshots"
SECTION_FILE = ROOT / "data" / "sections.json"
GENERATED = ROOT / "SanFranciscoLaw" / "Generated.lean"
BOARD = {
    2025: "https://sfbos.archive.sf.gov/ordinances-2025",
    2026: "https://www.sf.gov/ordinances-2026",
}
BOARD_PDF_HOSTS = {"media.api.sf.gov", "sfbos.archive.sf.gov", "sfbos.org", "www.sf.gov"}
TOC_HOST = "codelibrary.amlegal.com"
FILE_NO = re.compile(r"\d{6}\Z")
ORD_NO = re.compile(r"\d{4}-\d{2}\Z")
NAV_KINDS = {
    "article", "chapter", "division", "appendix", "part", "title", "subarticle",
    "subchapter", "section", "book", "aux", "volume", "edition",
}


class InvalidData(ValueError):
    """Malformed or ambiguous snapshot input. No generated output is written."""


def require(condition, message):
    if not condition:
        raise InvalidData(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump_json(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def plain(s):
    return " ".join(s.split())


class Rows(HTMLParser):
    """Read visible paragraphs/rows, not JavaScript, embedded state or comments."""
    def __init__(self, tag, split_tag):
        super().__init__(convert_charrefs=True)
        self.tag, self.split_tag = tag, split_tag
        self.row = None
        self.raw = []
        self.hidden = None

    def handle_starttag(self, tag, attrs):
        if self.hidden:
            return
        if tag in {"style", "script"}:
            self.hidden = tag
            return
        if tag == self.tag:
            self.row = [[], []]
        elif self.row is not None and tag == self.split_tag:
            self.row[0].append("\n")
        elif self.row is not None and tag == "a":
            links = [v for k, v in attrs if k == "href" and v]
            self.row[1].extend(links)

    def handle_endtag(self, tag):
        if self.hidden:
            if tag == self.hidden:
                self.hidden = None
            return
        if tag == self.tag and self.row is not None:
            cells, links = self.row
            self.raw.append(([plain(s) for s in "".join(cells).split("\n") if plain(s)], links))
            self.row = None

    def handle_data(self, data):
        if self.row is not None and not self.hidden:
            self.row[0].append(data)


def normalize_date(value):
    """Preserve source labels if the City didn't provide an ordinary date."""
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", value)
    if not m:
        return None
    mo, day, year = map(int, m.groups())
    try:
        return date(year, mo, day).isoformat()
    except ValueError:
        return None


def capture_board(html, year, observed_at):
    parser = Rows("tr", "td") if year == 2025 else Rows("p", "br")
    raw = html.decode("utf-8")
    parser.feed(raw)
    board_rows = []
    candidates = parser.raw
    if year == 2026:
        # The report has a record split over three paragraphs. Associate only
        # explicit continuation fields up to the next File Number paragraph.
        candidates = []
        for cells, urls in parser.raw:
            if cells and cells[0].startswith("File Number:"):
                candidates.append((cells.copy(), urls.copy()))
            elif cells and cells[0].startswith(("Enactment Number:", "Effective Date:")):
                require(bool(candidates), "orphan 2026 ordinance continuation")
                candidates[-1][0].extend(cells)
                candidates[-1][1].extend(urls)
    for cells, urls in candidates:
        if year == 2025:
            if not cells or not FILE_NO.fullmatch(cells[0]):
                continue
            require(len(cells) >= 4, f"unparsed 2025 ordinance table row: {cells}")
            file_no, ordinance_no = cells[:2]
            enactment_raw = ordinance_no
            effective_raw = "; ".join(cells[2:-1])
        else:
            details = {}
            for cell in cells:
                label, sep, value = cell.partition(":")
                if sep and label in {"File Number", "Enactment Number", "Effective Date"}:
                    require(label not in details, f"duplicate field {label}: {cells}")
                    details[label] = value.strip()
            require({"File Number", "Enactment Number", "Effective Date"}.issubset(details),
                    f"unparsed 2026 ordinance paragraph: {cells}")
            file_no = details["File Number"]
            enactment_raw = details["Enactment Number"]
            m = re.match(r"[oO]?(\d{4}-\d{2})\b", enactment_raw)
            require(m is not None, f"unparsed 2026 enactment number: {cells}")
            ordinance_no = m[1]
            effective_raw = details["Effective Date"]
        pdfs = [urljoin(BOARD[year], u) for u in urls if urlparse(u).path.lower().endswith(".pdf")]
        exact = [u for u in pdfs
                 if re.search(r"/o" + re.escape(ordinance_no) + r"(?:[._-])", urlparse(u).path, re.I)]
        require(len(exact) == 1, f"expected one matching official PDF for file {file_no}, got {pdfs}")
        board_rows.append({
            "position": len(board_rows) + 1,
            "enactment": ordinance_no,
            "enactmentAsListed": enactment_raw,
            "file": file_no,
            "effectiveDate": normalize_date(effective_raw),
            "effectiveAsListed": effective_raw,
            "document": exact[0],
            "relatedDocuments": [u for u in pdfs if u != exact[0]],
        })
    snapshot = {
        "source": {
            "kind": "board-of-supervisors-enacted-ordinances-index",
            "url": BOARD[year],
            "year": year,
            "observedAt": observed_at,
            "htmlSha256": hashlib.sha256(html).hexdigest(),
            "capture": "visible metadata and ordinance PDF hrefs; not ordinance text",
        },
        "entries": board_rows,
    }
    validate_board(snapshot, year)
    return snapshot


def check_positions(entries, group):
    require([row["position"] for row in entries] == list(range(1, len(entries) + 1)),
            f"{group}: positions not contiguous/in order")


def unique(rows, key, group):
    seen = set()
    for row in rows:
        k = key(row)
        require(k not in seen, f"{group}: duplicate identifier {k}")
        seen.add(k)
    return seen


def valid_https(url, hosts):
    parsed = urlparse(url)
    return parsed.scheme == "https" and parsed.netloc in hosts and not parsed.fragment


def validate_board(snapshot, year):
    source, rows = snapshot["source"], snapshot["entries"]
    require(source["year"] == year and source["url"] == BOARD[year], "invalid Board source")
    require(bool(re.fullmatch(r"[0-9a-f]{64}", source["htmlSha256"])), "invalid raw HTML hash")
    date.fromisoformat(source["observedAt"])
    # Catch a publisher template change that extracted zero or only a teaser.
    require(len(rows) >= 100, f"only {len(rows)} Board records for {year}; expected page-wide capture")
    check_positions(rows, str(year))
    unique(rows, lambda r: r["enactment"], str(year))
    # Some legislative systems can link more than one enacted number to a file;
    # keep the relation as data. The reconciliation case rejects an ambiguous join.
    for row in rows:
        require(bool(FILE_NO.fullmatch(row["file"])), f"bad Board file: {row['file']}")
        require(bool(ORD_NO.fullmatch(row["enactment"])) and row["enactment"].endswith(f"-{year % 100:02}"),
                f"bad enactment for {year}: {row['enactment']}")
        require(valid_https(row["document"], BOARD_PDF_HOSTS), f"non-official PDF: {row['document']}")
        require(row["effectiveDate"] == normalize_date(row["effectiveAsListed"]), f"date mismatch: {row}")
    return rows


def nav_id(row):
    return f"{row['volume']}:{row['kind']}:{row['number']}"


def validate(codes, board_snapshots, pilot):
    groups, nav = codes["groups"], codes["entries"]
    known_groups = unique(groups, lambda x: x["key"], "volumes")
    require(len(groups) >= 19 and len(nav) >= 600, "overview snapshot truncated")
    require(valid_https(codes["source"]["url"], {TOC_HOST}), "wrong code catalogue authority")
    date.fromisoformat(codes["source"]["observedAt"])
    for group in groups:
        require(valid_https(group["url"], {TOC_HOST}), f"invalid volume URL: {group}")
        require("/" + group["key"] + "/" in group["url"], f"volume key/URL disagreement: {group}")
    check_positions(nav, "navigation")
    known_nav = unique(nav, nav_id, "navigation")
    roots = set()
    current = None
    for row in nav:
        require(row["volume"] in known_groups, f"unknown volume: {row['volume']}")
        require(row["kind"] in NAV_KINDS and re.fullmatch(r"[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*", row["number"]),
                f"invalid navigation row: {row}")
        require(row["status"] in {None, "reserved", "repealed"}, f"bad displayed disposition: {row}")
        if row["kind"] == "volume":
            require(row["number"] == "root", f"invalid volume root: {row}")
            current = row["volume"]
            roots.add(current)
        require(current == row["volume"], f"navigation scope drift: {row}")
    require(roots == known_groups, "catalogue volume without root")
    all_enactments = []
    for year, snapshot in board_snapshots.items():
        all_enactments.extend(validate_board(snapshot, year))
    unique(all_enactments, lambda x: x["enactment"], "Board enactments")

    known_sections = unique(pilot["sections"], lambda x: x["id"], "selected sections")
    for row in pilot["sections"]:
        require(row["container"] in known_nav, f"unknown section container: {row['container']}")
        require(row["id"].startswith(row["container"].split(":", 1)[0] + ":"), f"section in wrong code: {row}")
        require(valid_https(row["url"], {TOC_HOST}), f"invalid provision URL: {row['url']}")
    unique(pilot["references"], lambda x: (x["from"], x["to"]), "selected reference edges")
    for row in pilot["references"]:
        require(row["from"] in known_sections and row["to"] in known_sections,
                f"unresolved selected reference: {row['from']} -> {row['to']}")
    unique(pilot["publisherClaims"], lambda x: x["id"], "publisher claims")
    for row in pilot["publisherClaims"]:
        require(valid_https(row["source"], {TOC_HOST}) and FILE_NO.fullmatch(row["file"])
                and ORD_NO.fullmatch(row["publishedNumber"]), f"malformed publisher claim: {row}")
        require(sum(e["file"] == row["file"] for e in all_enactments) == 1,
                f"publisher claim cannot be uniquely joined to the Board: {row['id']}")
    return all_enactments


def string(value):
    return json.dumps(value, ensure_ascii=False)


def lean_rows(name, typ, records):
    return [f"def {name} : List {typ} := [", ",\n".join("  " + row for row in records), "]", ""]


def lean_output(codes, board_snapshots, pilot):
    enactments = validate(codes, board_snapshots, pilot)
    rows = [
        "-- Generated by tools/catalog.py. Changes belong in data/, not here.",
        "import SanFranciscoLaw.Model",
        "",
        "namespace SanFranciscoLaw",
        "",
    ]
    rows += lean_rows("volumes", "Volume", [
        f"⟨{string(v['key'])}, {string(v['title'])}, {string(v['url'])}⟩" for v in codes["groups"]
    ])
    rows += lean_rows("navigation", "NavNode", [
        f"⟨{string(nav_id(r))}, {string(r['volume'])}, {r['position']}, {string(r['status'] or 'unmarked')}⟩"
        for r in sorted(codes["entries"], key=nav_id)
    ])
    rows += lean_rows("enactments", "Ordinance", [
        f"⟨{string(r['enactment'])}, {string(r['file'])}, {string(r['effectiveDate'] or r['effectiveAsListed'])}, {string(r['document'])}⟩"
        for r in sorted(enactments, key=lambda x: x["enactment"])
    ])
    rows += lean_rows("provisions", "Provision", [
        f"⟨{string(r['id'])}, {string(r['container'])}, {string(r['citation'])}, {string(r['url'])}⟩"
        for r in sorted(pilot["sections"], key=lambda x: x["id"])
    ])
    rows += lean_rows("citationEdges", "CitationEdge", [
        f"⟨{string(r['from'])}, {string(r['to'])}⟩" for r in pilot["references"]
    ])
    rows += lean_rows("publisherClaims", "PublisherClaim", [
        f"⟨{string(r['id'])}, {string(r['file'])}, {string(r['publishedNumber'])}, {string(r['source'])}⟩"
        for r in pilot["publisherClaims"]
    ])
    return "\n".join(rows + ["end SanFranciscoLaw", ""])


def load_inputs():
    return (read_json(SNAPS / "code-index.json"),
            {year: read_json(SNAPS / f"ordinances-{year}.json") for year in BOARD},
            read_json(SECTION_FILE))


def snapshot_diff(old, new):
    require(old["source"]["kind"] == new["source"]["kind"], "cannot diff unlike snapshot types")
    if "year" in old["source"]:
        year = old["source"]["year"]
        require(year == new["source"]["year"], "cannot diff different Board index years")
        validate_board(old, year)
        validate_board(new, year)
        key = lambda r: r["enactment"]
    else:
        key = nav_id
        unique(old["entries"], key, "old navigation")
        unique(new["entries"], key, "new navigation")
    a, b = ({key(row): row for row in x["entries"]} for x in (old, new))
    return {"added": sorted(b.keys() - a.keys()),
            "removed": sorted(a.keys() - b.keys()),
            "changed": {k: {
                field: {"old": a[k].get(field), "new": b[k].get(field)}
                for field in sorted((a[k].keys() | b[k].keys()) - {"position"})
                if a[k].get(field) != b[k].get(field)
            } for k in sorted(a.keys() & b.keys())
              if {x: y for x, y in a[k].items() if x != "position"}
                 != {x: y for x, y in b[k].items() if x != "position"}}}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("generate")
    sub.add_parser("check")
    diff = sub.add_parser("diff")
    diff.add_argument("old", type=Path)
    diff.add_argument("new", type=Path)
    capture = sub.add_parser("capture-ordinances")
    capture.add_argument("year", type=int, choices=BOARD)
    capture.add_argument("html", type=Path, help="a local copy of the City page")
    capture.add_argument("--observed-at", required=True, metavar="YYYY-MM-DD")
    capture.add_argument("--output", type=Path, required=True)
    args = p.parse_args(argv)
    try:
        if args.command == "capture-ordinances":
            doc = capture_board(args.html.read_bytes(), args.year, args.observed_at)
            args.output.write_text(dump_json(doc), encoding="utf-8")
            print(f"{len(doc['entries'])} Board ordinance rows -> {args.output}")
            return 0
        if args.command == "diff":
            print(dump_json(snapshot_diff(read_json(args.old), read_json(args.new))), end="")
            return 0
        codes, board, pilot = load_inputs()
        content = lean_output(codes, board, pilot)
        if args.command == "generate":
            GENERATED.write_text(content, encoding="utf-8")
        else:
            require(GENERATED.read_text(encoding="utf-8") == content,
                    "generated Lean is stale: run python3 tools/catalog.py generate")
        print(f"{len(codes['groups'])} volumes, {len(codes['entries'])} navigation rows, "
              + ", ".join(f"{len(n['entries'])} Board rows ({y})" for y, n in board.items())
              + f", {len(pilot['sections'])} pinpoint section records, {len(pilot['references'])} selected edges")
    except (InvalidData, OSError, ValueError, KeyError, TypeError) as error:
        print(f"catalog: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
