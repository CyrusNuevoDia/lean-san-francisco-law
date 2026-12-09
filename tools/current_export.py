#!/usr/bin/env python3
"""Project section locations from authorized American Legal Publishing HTML exports.

Input HTML stays outside the repository. Output contains no text or headings,
only identifiers, ordinal positions, source URLs and byte digests.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from bisect import bisect_right
from collections import defaultdict
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
NAV = ROOT / "data/snapshots/code-index.json"
OUTPUT = ROOT / "data/coverage/current-export.json"
AUXILIARY = {"sf_ordtable", "sf_zoningmaps"}
SECTION_CLASSES = {"section", "level-section"}
BIC_PREFIXES = {
    "bic:building":"B", "bic:electrical":"E", "bic:existing-building":"EX", "bic:green-building":"G",
    "bic:housing":"H", "bic:mechanical":"M", "bic:plumbing":"P",
}
BIC_ROOTS = {
    "rid-" + x["sourceUrl"].rsplit("/",1)[-1]:x["scope"]
    for x in json.loads((ROOT/"data/edition-notices.json").read_text())["pages"] if x["scope"] in BIC_PREFIXES
}
RECEIPT_FIELDS = {"collection", "input", "selection", "expectedSectionMarkers"}
COLLECTION = re.compile(r"sf_[a-z]+")
RID = re.compile(r"rid-(0-0-0-[0-9]+)")
PRINTED = r"(?:[A-Z]{1,5}[- ]?)?\d[A-Z0-9]*(?:[.-][A-Z0-9]+)*(?:\([A-Z0-9]+\))*"
PRINTED_NUMBER = re.compile(r"^(?:(?:SECTION|SEC)\s+|SEC\.\s*|§\s*)(" + PRINTED + r")(?=$|[\s.:;—–])", re.I)
SHA = re.compile(r"[0-9a-f]{64}")
MAX_BYTES = 150_000_000


def normalize(text: str) -> str:
    return " ".join(text.split())


def pointer(collection: str, anchor: str) -> str:
    match = RID.fullmatch(anchor)
    if not COLLECTION.fullmatch(collection) or match is None:
        raise ValueError("invalid publisher section destination")
    return f"https://codelibrary.amlegal.com/codes/san_francisco/latest/{collection}/{match[1]}"


class ExportHTML(HTMLParser):
    """Read only publisher export markup; never retrieve URLs or render code."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.styles: set[str] = set()
        self.markers: list[str] = []
        self.markerLocations: list[tuple[int, int]] = []
        self.bicRoots: list[tuple[tuple[int,int],str]] = []
        self.sections: list[dict] = []
        self.closed_html = self.closed_body = self.doc_started = False
        self.active: dict | None = None
        self.depth = 0
        self.heading_tag = None
        self.deleted = False
        self.reserved = False

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        classes = set((attr.get("class") or "").lower().split())
        if tag == "html":
            self.doc_started = True
        if tag == "link":
            href = urlsplit(attr.get("href") or "")
            suffix = href.path.rsplit("/", 1)[-1].lower()
            if (href.scheme == "https" and href.hostname == "export.amlegal.com" and
                    href.path.startswith("/media/") and suffix.endswith(".css") and COLLECTION.fullmatch(suffix[:-4])):
                self.styles.add(suffix[:-4])
        if tag == "codeoptions" and SECTION_CLASSES & classes:
            anchor = attr.get("destid") or ""
            if RID.fullmatch(anchor) is None:
                raise ValueError("malformed section CodeOptions destination")
            self.markers.append(anchor)
            line, col = self.getpos()
            self.markerLocations.append((line, col + 1))
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"} and self.active is not None:
            self.heading_tag = tag
            self.deleted |= "section-deleted" in classes
            self.reserved |= "section-reserved" in classes
        if tag == "a" and self.active is not None and (attr.get("id") or "").startswith("JD_"):
            title = normalize(attr.get("title") or "")
            if self.heading_tag and re.fullmatch(PRINTED, title, re.I):
                self.active["numericHeadingAnchors"].append(title.upper())
            elif re.fullmatch(r"20\d{2}\s+Ordinances", title, re.I):
                self.active["isOrdinanceList"] = True
        if tag == "div":
            if "level-code" in classes and attr.get("id") in BIC_ROOTS:
                line, col = self.getpos()
                self.bicRoots.append(((line,col+1),BIC_ROOTS[attr["id"]]))
            if self.active is not None:
                self.depth += 1
            if {"toc-destination", "rbox"} <= classes and SECTION_CLASSES & classes:
                anchor = attr.get("id") or ""
                if self.active is not None or RID.fullmatch(anchor) is None:
                    raise ValueError("nested or malformed publisher section destination")
                line, col = self.getpos()
                self.active = {"anchor": anchor, "htmlLine": line, "htmlColumn": col + 1,
                               "prefix": "", "numericHeadingAnchors": [], "isOrdinanceList": False}
                self.depth = 1
                self.heading_tag = None
                self.deleted = self.reserved = False

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag != "div":
            self.handle_endtag(tag)

    def handle_data(self, data):
        if self.active is not None and self.heading_tag and len(self.active["prefix"]) < 384:
            self.active["prefix"] = (self.active["prefix"] + " " + data.strip())[:400]

    def handle_endtag(self, tag):
        if tag == self.heading_tag:
            self.heading_tag = None
        if tag == "html":
            self.closed_html = True
        if tag == "body":
            self.closed_body = True
        if tag == "div" and self.active is not None:
            self.depth -= 1
            if self.depth == 0:
                row = self.active
                m = PRINTED_NUMBER.match(normalize(row.pop("prefix")))
                candidates = sorted(set(row.pop("numericHeadingAnchors")))
                if m:
                    row["printedSection"] = m[1].upper()
                    row["identifierEvidence"] = "printed_heading"
                    if candidates and row["printedSection"] not in candidates:
                        row["identifierEvidence"] = "heading_and_anchor_disagree"
                        row["candidateAnchorIdentifiers"] = candidates
                elif len(candidates) == 1:
                    row["printedSection"] = candidates[0]
                    row["identifierEvidence"] = "numbered_heading_anchor"
                else:
                    row["printedSection"] = None
                    row["identifierEvidence"] = "none"
                is_list = row.pop("isOrdinanceList")
                row["status"] = ("deleted_as_marked" if self.deleted else "reserved_as_marked" if self.reserved else
                                 "ordinance_list" if is_list else "unmarked")
                self.sections.append(row)
                self.active = None


def read_html(raw: bytes, *, combined: bool = False) -> ExportHTML:
    if not 0 < len(raw) <= MAX_BYTES:
        raise ValueError("input outside allowed export size")
    try:
        decoded = raw.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise ValueError("input does not decode as publisher UTF-8 HTML") from e
    parser = ExportHTML()
    parser.feed(decoded)
    parser.close()
    if not (parser.doc_started and parser.closed_html and parser.closed_body) or parser.active is not None:
        raise ValueError("partial or unsupported HTML document")
    if not combined:
        paired_markers(parser.markers, parser.sections)
    return parser


def paired_markers(markers: list[str], sections: list[dict]) -> None:
    anchors = [r["anchor"] for r in sections]
    if len(markers) != len(set(markers)) or len(anchors) != len(set(anchors)):
        raise ValueError("repeated section markers or destination anchors")
    if set(markers) != set(anchors):
        raise ValueError("CodeOptions and section destinations disagree")


def matter_title(value: str) -> str:
    upper = re.sub(r"[^A-Z0-9]+", " ", value.upper()).strip()
    return re.sub(r"^(CITY AND COUNTY OF SAN FRANCISCO |SAN FRANCISCO |THE )+", "", upper)


class BundleRoots(HTMLParser):
    """Identify collection boundaries by both a known root anchor and its title."""
    def __init__(self, requested: set[str]):
        super().__init__(convert_charrefs=True)
        self.requested = requested
        self.roots = dict()
        for g in json.loads(NAV.read_text())["groups"]:
            key = g["key"]
            if key not in requested:
                continue
            anchor = "rid-" + g["url"].rsplit("/",1)[1]
            titles = {matter_title(g["title"])}
            titles.update({
                "sf_charter": {"CHARTER"},
                "sf_ordtable": {"COMPREHENSIVE ORDINANCE TABLE"},
                "sf_building": {"BUILDING INSPECTION COMMISSION CODES"},
            }.get(key, set()))
            self.roots[key] = (anchor, titles)
        self.anchors = {a for a, _ in self.roots.values()}
        self.active = []
        self.found = []
        self.depth = 0
        self.body = False

    def handle_starttag(self, tag, attrs):
        if tag == "body":
            self.body = True
        if tag == "div" and self.body:
            self.depth += 1
            d = dict(attrs)
            anchor = d.get("id")
            classes = (d.get("class") or "").lower().split()
            if "rbox" in classes and anchor in self.anchors:
                line, col = self.getpos()
                self.active.append([self.depth, (line, col + 1), anchor, ""])

    def handle_data(self, data):
        for item in self.active:
            if len(item[3]) < 192:
                item[3] = (item[3] + " " + data.strip())[:200]

    def handle_endtag(self, tag):
        if tag == "div" and self.body:
            if self.active and self.active[-1][0] == self.depth:
                _, loc, anchor, title = self.active.pop()
                for key, (root, labels) in self.roots.items():
                    if anchor == root and matter_title(title) in labels:
                        self.found.append((loc, key))
            self.depth -= 1
        if tag == "body":
            self.body = False


def namespace_alias(scope: str, printed: str, name: str) -> bool:
    prefix = BIC_PREFIXES.get(scope)
    return bool(prefix and (name == prefix + printed or
        scope == "bic:plumbing" and printed.endswith(".0") and name == prefix + printed[:-2]))


def building_scopes(parser: ExportHTML, rows: list[dict]) -> None:
    roots = sorted(parser.bicRoots)
    if (len(roots) != len(BIC_PREFIXES) or {key for _,key in roots} != set(BIC_PREFIXES)):
        raise ValueError("Building Inspection export lacks all seven verified subcode roots")
    locations = [loc for loc,_ in roots]
    for row in rows:
        i = bisect_right(locations, (row["htmlLine"],row["htmlColumn"])) - 1
        if i < 0:
            raise ValueError("Building Inspection section precedes its source subcode root")
        scope = roots[i][1]
        row["buildingCodeScope"] = scope
        if (row["identifierEvidence"] == "heading_and_anchor_disagree" and
                all(namespace_alias(scope,row["printedSection"],other) for other in row["candidateAnchorIdentifiers"])):
            row["identifierEvidence"] = "namespaced_building_anchor"


def partition(raw: bytes, parser: ExportHTML, keys: set[str]) -> dict:
    if len(keys) == 1:
        key = next(iter(keys))
        paired_markers(parser.markers, parser.sections)
        if key == "sf_building":
            building_scopes(parser,parser.sections)
        return {key: (parser.markers, parser.sections)}
    roots = BundleRoots(keys)
    roots.feed(raw.decode("utf-8-sig"))
    roots.close()
    boundaries = sorted(roots.found)
    if len(boundaries) != len(keys) or set(k for _, k in boundaries) != keys:
        missing = keys - {k for _, k in boundaries}
        raise ValueError(f"cannot prove each bundled collection boundary; missing={sorted(missing)}")
    starts = [loc for loc, _ in boundaries]
    parts = {key: ([], []) for key in keys}
    def scope(location):
        i = bisect_right(starts, location) - 1
        if i < 0:
            raise ValueError("section evidence precedes independently identified first collection root")
        return boundaries[i][1]
    for anchor, loc in zip(parser.markers, parser.markerLocations, strict=True):
        parts[scope(loc)][0].append(anchor)
    for row in parser.sections:
        parts[scope((row["htmlLine"], row["htmlColumn"]))][1].append(row)
    for key, (markers, rows) in parts.items():
        paired_markers(markers, rows)
        if key == "sf_building":
            building_scopes(parser,rows)
    return parts


def index_state():
    data = json.loads(NAV.read_text())
    return data["source"]["edition"], {x["key"]: x["url"] for x in data["groups"]}


def canonical_date(value: str) -> bool:
    return isinstance(value, str) and date.fromisoformat(value).isoformat() == value


def capture(folder: Path, receipt: dict) -> dict:
    edition, known = index_state()
    if (set(receipt) != {"edition", "observedAt", "exports"} or receipt["edition"] != edition or
            not canonical_date(receipt["observedAt"]) or not receipt["exports"]):
        raise ValueError("intake receipt lacks an exact frozen-edition observation")
    batches = defaultdict(dict)
    exports = []
    used_keys = set()
    for item in receipt["exports"]:
        if set(item) != RECEIPT_FIELDS:
            raise ValueError("intake receipt export fields are incomplete")
        key = item["collection"]
        file = item["input"]
        expected = item["expectedSectionMarkers"]
        if (key not in known or item["selection"] != "entire_collection" or
                not isinstance(expected, int) or isinstance(expected, bool) or expected < 0):
            raise ValueError("explicit collection selection and evidence count required")
        if not re.fullmatch(r"[A-Za-z0-9_.-]+\.html?", file) or key in used_keys:
            raise ValueError("unexpected local source or repeated collection")
        used_keys.add(key)
        batches[file][key] = item
    for file, batch in batches.items():
        path = folder / file
        if not path.is_file() or path.is_symlink() or path.stat().st_size > MAX_BYTES:
            raise ValueError("source path must be a size-bounded regular local export")
        data = path.read_bytes()
        keys = set(batch)
        parsed = read_html(data, combined=len(keys) > 1)
        if parsed.styles != keys:
            raise ValueError(f"collection ownership must match publisher stylesheets: {keys}: {parsed.styles}")
        parts = partition(data, parsed, keys)
        for key, (markers, unindexed) in parts.items():
            expected = batch[key]["expectedSectionMarkers"]
            if len(markers) != expected:
                raise ValueError(f"captured section-marker count differs from intake evidence: {key}")
            rows = [dict(r, position=i, url=pointer(key, r["anchor"])) for i, r in enumerate(unindexed, 1)]
            exports.append({
                "collection": key,
                "sourceUrl": known[key],
                "sha256": hashlib.sha256(data).hexdigest(),
                "bytes": len(data),
                "collectionsInSource": sorted(keys),
                "selection": batch[key]["selection"],
                "sectionMarkerCount": expected,
                "printedIdentifierCount": sum(r["printedSection"] is not None for r in rows),
                "rows": rows,
            })
    docs = sorted(exports, key=lambda row: row["collection"])
    result = {"edition": edition, "observedAt": receipt["observedAt"],
              "schemaVersion": 1, "exports": docs,
              "missingCollections": sorted(set(known) - {d["collection"] for d in docs})}
    validate(result)
    return result


def validate(data: dict) -> None:
    edition, known = index_state()
    if (set(data) != {"schemaVersion", "edition", "observedAt", "exports", "missingCollections"} or
            data["schemaVersion"] != 1 or data["edition"] != edition or not canonical_date(data["observedAt"])):
        raise ValueError("unknown export schema or edition")
    exports = data["exports"]
    keys = [d["collection"] for d in exports]
    if not keys or keys != sorted(set(keys)) or set(keys) - set(known):
        raise ValueError("repeated, unordered, or unknown publisher collection")
    if data["missingCollections"] != sorted(set(known) - set(keys)):
        raise ValueError("coverage denominator drift")
    by_sha = defaultdict(list)
    for doc in exports:
        by_sha[doc["sha256"]].append(doc)
    for documents in by_sha.values():
        declared = sorted(doc["collection"] for doc in documents)
        if any(doc["collectionsInSource"] != declared or doc["bytes"] != documents[0]["bytes"] for doc in documents):
            raise ValueError("same bytes reattributed without verified exporter-bundle scope")
    for doc in exports:
        if set(doc) != {"collection", "sourceUrl", "sha256", "bytes", "selection", "sectionMarkerCount",
                        "printedIdentifierCount", "collectionsInSource", "rows"}:
            raise ValueError("unexpected export metadata keys")
        key = doc["collection"]
        if (doc["sourceUrl"] != known[key] or doc["selection"] != "entire_collection" or
                not SHA.fullmatch(doc["sha256"]) or not 0 < doc["bytes"] <= MAX_BYTES):
            raise ValueError("wrong source provenance or capture selection")
        rows = doc["rows"]
        if (len(rows) != doc["sectionMarkerCount"] or
                sum(r["printedSection"] is not None for r in rows) != doc["printedIdentifierCount"] or
                not rows and key not in AUXILIARY):
            raise ValueError("empty or inconsistent section-marker projection")
        if len({r["anchor"] for r in rows}) != len(rows):
            raise ValueError("duplicate publisher section destination")
        last_location = (0,0)
        for i, r in enumerate(rows, 1):
            location = (r["htmlLine"], r["htmlColumn"])
            fields = {"anchor", "position", "htmlLine", "htmlColumn", "printedSection", "url", "status",
                      "identifierEvidence"}
            if key == "sf_building":
                fields.add("buildingCodeScope")
                if r.get("buildingCodeScope") not in BIC_PREFIXES:
                    raise ValueError("missing or unrecognized Building Inspection subcode scope")
            if r["identifierEvidence"] in {"heading_and_anchor_disagree","namespaced_building_anchor"}:
                fields.add("candidateAnchorIdentifiers")
                alternatives = r.get("candidateAnchorIdentifiers",[])
                if (not alternatives or alternatives != sorted(set(alternatives)) or r["printedSection"] in alternatives
                        or not all(re.fullmatch(PRINTED,x) for x in alternatives)):
                    raise ValueError("disputed heading must retain its other structural identifier")
                if (r["identifierEvidence"] == "namespaced_building_anchor" and
                    (key != "sf_building" or not all(namespace_alias(r["buildingCodeScope"],r["printedSection"],x)
                                                   for x in alternatives))):
                    raise ValueError("Building Inspection namespace does not match the source subcode")
            if (set(r) != fields or r["position"] != i or min(location) < 1 or
                    location <= last_location or r["url"] != pointer(key, r["anchor"]) or
                    r["status"] not in {"deleted_as_marked", "reserved_as_marked", "ordinance_list", "unmarked"} or
                    r["identifierEvidence"] not in {"printed_heading", "numbered_heading_anchor",
                                                     "heading_and_anchor_disagree", "namespaced_building_anchor", "none"} or
                    (r["printedSection"] is None) != (r["identifierEvidence"] == "none") or
                    r["printedSection"] is not None and not re.fullmatch(PRINTED, r["printedSection"])):
                raise ValueError("invalid, reordered, or misattributed publisher section evidence")
            last_location = location


def summary(data: dict) -> None:
    for doc in data["exports"]:
        print(f"{doc['collection']}: {doc['sectionMarkerCount']} section destinations, "
              f"{doc['printedIdentifierCount']} printed identifiers")
    count = len(data["exports"])
    print(f"{data['edition']} coverage: {count}/{count + len(data['missingCollections'])} exported collections; "
          f"{sum(d['sectionMarkerCount'] for d in data['exports'])} structural section destinations.")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="action", required=True)
    c = commands.add_parser("capture")
    c.add_argument("input", type=Path)
    c.add_argument("receipt", type=Path)
    c.add_argument("--output", type=Path, required=True)
    i = commands.add_parser("inspect")
    i.add_argument("html", type=Path)
    l = commands.add_parser("lookup")
    l.add_argument("collection")
    l.add_argument("identifier")
    commands.add_parser("check")
    a = p.parse_args()
    if a.action == "inspect":
        from collections import Counter
        raw = a.html.read_bytes()
        parsed = read_html(raw, combined=True)
        _, known = index_state()
        if not parsed.styles or parsed.styles - set(known):
            raise ValueError("missing or unrecognized publisher stylesheet")
        parts = partition(raw, parsed, parsed.styles)
        print(json.dumps({"styles": sorted(parsed.styles),
                          "collections": {key: {"sectionMarkers": len(markers),
                              "statuses": dict(Counter(x["status"] for x in rows)),
                              "identifierEvidence": dict(Counter(x["identifierEvidence"] for x in rows)),
                              "printedIdentifiers": sum(x["printedSection"] is not None for x in rows)}
                            for key, (markers, rows) in parts.items()}}, sort_keys=True))
        return
    if a.action == "capture":
        data = capture(a.input, json.loads(a.receipt.read_text()))
        a.output.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
    else:
        data = json.loads(OUTPUT.read_text())
        validate(data)
    if a.action == "lookup":
        hits = [r for doc in data["exports"] if doc["collection"] == a.collection
                for r in doc["rows"] if a.identifier.upper() == r["printedSection"] or a.identifier == r["anchor"]
                or a.identifier.upper() in r.get("candidateAnchorIdentifiers",[])]
        for x in hits:
            message = f"{a.collection}:{x['printedSection'] or x['anchor']} — {x['url']}"
            if x.get("buildingCodeScope"):
                message += " [" + x["buildingCodeScope"] + "]"
            if x["identifierEvidence"] == "namespaced_building_anchor":
                message += " (publisher subcode alias " + ", ".join(x["candidateAnchorIdentifiers"]) + ")"
            if x["identifierEvidence"] == "heading_and_anchor_disagree":
                message += " (export anchor also labels " + ", ".join(x["candidateAnchorIdentifiers"]) + "; not reconciled)"
            print(message)
        if not hits:
            if a.collection in data["missingCollections"]:
                print(f"Collection not yet captured: {a.collection}")
            else:
                print(f"No matching destination in the captured edition: {a.collection}:{a.identifier}")
            raise SystemExit(2)
    else:
        summary(data)


if __name__ == "__main__":
    main()
