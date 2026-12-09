#!/usr/bin/env python3
"""Index source locators in selected signed 2025 enactments operative in 2026.

This deliberately does not reconstruct or redistribute a consolidated code.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from signed import ROOT, classify_first_page, fetch_one, official

REGISTER = ROOT / "data/snapshots/ordinances-2025.json"
OUTPUT = ROOT / "data/coverage/recent-enactments.json"
FAMILY = "0245-25"
HOUSING = "0232-25"
EVIDENCE_KIND = "printed_heading_candidate"
HEADER = re.compile(
    r"^\s*(?:\d{1,2}[ \t]+)?\[?SEC\.[ \t]+"
    r"((?:[A-Z]{1,3})?\d[A-Z0-9]*(?:[.-][A-Z0-9]+)*)(?:\.(?=\s|$)|(?=\s|$))"
)
DATE = re.compile(r"January\s+1,\s+2026", re.I)


@dataclass(frozen=True)
class Source:
    file: str
    code: str
    operative_clause: int
    body_start: int
    body_end: int
    kind: str


SOURCES = {
    "0226-25": Source("250955", "sf_plumbing", 5, 4, 4, "incorporation_by_reference"),
    "0227-25": Source("250956", "sf_mechanical", 5, 4, 4, "incorporation_by_reference"),
    "0228-25": Source("250957", "sf_electrical", 5, 4, 4, "incorporation_by_reference"),
    "0229-25": Source("250958", "sf_greenbuilding", 6, 5, 5, "incorporation_by_reference"),
    "0230-25": Source("250959", "sf_existingbuilding", 5, 4, 4, "incorporation_by_reference"),
    "0231-25": Source("250960", "sf_building", 5, 4, 4, "incorporation_by_reference"),
    HOUSING: Source("250975", "sf_housing", 17, 3, 16, "printed_housing_amendment"),
    FAMILY: Source("250701", "sf_planning", 465, 11, 463, "printed_zoning_amendment"),
}
TRIENNIAL_FLOOR = "2026-01-01"
SCOPE = "Selected signed enactments, not a complete or consolidated code"


def register() -> dict:
    entries = {row["enactment"]: row for row in json.loads(REGISTER.read_text())["entries"]}
    for key, source in SOURCES.items():
        row = entries[key]
        if row["file"] != source.file or not official(row["document"]):
            raise ValueError(f"Which enactment or URL did the Board change? {key}")
    return entries


def get_pages(pdf: Path) -> list[str]:
    data = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], check=True,
                          capture_output=True, encoding="utf-8", timeout=40).stdout
    return data.rstrip("\f").split("\f")


def normalized(page: str) -> str:
    return " ".join(re.sub(r"(?m)^\s*\d{1,2}[ \t]+", " ", page).split())


def scoped_dates(source: Source, row: dict, pages: list[str]) -> list[dict]:
    page = source.operative_clause
    date_text = normalized(pages[page - 1] + "\n" + pages[page])
    if source.kind != "printed_zoning_amendment":
        if ("Effective and Operative Dates" not in date_text or not DATE.search(date_text) or
                not re.search(r"effective date if the effective date is later", date_text, re.I)):
            raise ValueError(f"Triennial operative clause no longer verified for {row['enactment']}")
        return [{"scope": "signed_triennial_clause", "operativeDate": max(TRIENNIAL_FLOOR, row["effectiveDate"]),
                 "pages": [page, page + 1] if source.kind == "printed_housing_amendment" else [page]}]
    markers = ("Effective and Operative Dates Outside the Coastal Zone",
               "operative upon its effective date", "Effective and Operative Dates in the Coastal Zone",
               "operative in the Coastal Zone Permit Area upon final certification",
               "operative in the Coastal Zone Permit Area 30 days after enactment of the modifications")
    if any(marker.lower() not in date_text.lower() for marker in markers):
        raise ValueError("Family Zoning geographic operative clauses need review")
    return [
        {"scope": "outside_coastal_zone_permit_area", "operativeDate": row["effectiveDate"], "pages": [page]},
        {"scope": "coastal_zone_certification_or_later_modified_enactment", "operativeDate": None,
         "pages": [page, page + 1]},
    ]


def body_rows(source: Source, pages: list[str]) -> list[dict]:
    if source.kind == "incorporation_by_reference":
        page = normalized(pages[source.body_start - 1])
        if (f"Board File No. {source.file}" not in page or
                not re.search(r"incorporated into this ordinance by reference as though fully set forth", page, re.I)):
            raise ValueError(f"Source must identify an incorporation-by-reference page: {source.file}")
        return []
    out = []
    for page_number in range(source.body_start, source.body_end + 1):
        content = pages[page_number - 1]
        code = source.code
        business_page = page_number == source.body_end and source.kind == "printed_zoning_amendment"
        for line, raw in enumerate(content.splitlines(), 1):
            if business_page and "Section 14. Article 1 of the Business and Tax Regulations Code" in raw:
                code = "sf_business"
            if business_page and "Section 15. The Planning Code is hereby amended" in raw:
                if code != "sf_business":
                    raise ValueError("Business Code boundary not present in the signed zoning text")
                break
            match = HEADER.match(raw)
            if match:
                out.append({"code": code, "section": match[1], "page": page_number,
                            "textLayerLine": line, "kind": EVIDENCE_KIND})
    if source.kind == "printed_zoning_amendment" and not any(h["code"] == "sf_business" for h in out):
        raise ValueError("Business Code heading not present between signed scope markers")
    if not out:
        raise ValueError(f"No printed heading results for {source.file}")
    return out


def capture(folder: Path) -> dict:
    entries = register()
    docs = []
    for key, source in SOURCES.items():
        row = entries[key]
        path = folder / f"{key}.pdf"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        pages = get_pages(path)
        file, number, _ = classify_first_page(pages[0])
        if (file, number) != (source.file, key):
            raise ValueError(f"Signed header disagrees with Board register: {key}")
        docs.append({"enactment": key, "boardFile": file, "code": source.code,
                     "sourceUrl": row["document"], "sha256": digest, "pageCount": len(pages),
                     "boardRegisterEffectiveDate": row["effectiveDate"],
                     "evidenceKind": source.kind,
                     "incorporationPage": source.body_start if source.kind == "incorporation_by_reference" else None,
                     "operativeClauses": scoped_dates(source, row, pages),
                     "headings": body_rows(source, pages)})
    result = {"scope": SCOPE, "documents": docs}
    validate(result)
    return result


def validate(result: dict) -> None:
    items = result["documents"]
    entries = register()
    if (result["scope"] != SCOPE or [d["enactment"] for d in items] != list(SOURCES)):
        raise ValueError("Missing, extra, or reordered signed enactment evidence")
    for doc in items:
        key = doc["enactment"]
        spec = SOURCES[key]
        row = entries[key]
        if (doc["boardFile"], doc["sourceUrl"], doc["boardRegisterEffectiveDate"], doc["code"], doc["evidenceKind"]
            ) != (spec.file, row["document"], row["effectiveDate"], spec.code, spec.kind):
            raise ValueError("Signed evidence differs from the independent Board register or scope map")
        if not re.fullmatch(r"[0-9a-f]{64}",doc["sha256"]) or doc["pageCount"] < spec.operative_clause + 1:
            raise ValueError("Invalid signed PDF digest or page bound")
        locators = [(h["page"], h["textLayerLine"]) for h in doc["headings"]]
        if locators != sorted(set(locators)):
            raise ValueError("Printed locators must be unique and ordered")
        by_reference = spec.kind == "incorporation_by_reference"
        if by_reference != (not doc["headings"]) or doc["incorporationPage"] != (spec.body_start if by_reference else None):
            raise ValueError("Do not misrepresent incorporation by reference as actual provision text")
        for h in doc["headings"]:
            code = "sf_business" if key == FAMILY and h["page"] == spec.body_end else spec.code
            if (not spec.body_start <= h["page"] <= spec.body_end or h["textLayerLine"] < 1 or h["code"] != code or
                    h["kind"] != EVIDENCE_KIND or not re.fullmatch(r"[A-Z0-9]+(?:[.-][A-Z0-9]+)*",h["section"])):
                raise ValueError("Invalid code edition scope or printed identifier")
        expected_operatives = (
            [{"scope": "outside_coastal_zone_permit_area", "operativeDate": row["effectiveDate"], "pages": [465]},
             {"scope": "coastal_zone_certification_or_later_modified_enactment", "operativeDate": None,
              "pages": [465, 466]}] if key == FAMILY else
            [{"scope": "signed_triennial_clause", "operativeDate": max(TRIENNIAL_FLOOR, row["effectiveDate"]),
              "pages": [spec.operative_clause, spec.operative_clause + 1] if key == HOUSING else [spec.operative_clause]}]
        )
        if doc["operativeClauses"] != expected_operatives:
            raise ValueError("Do not infer an operative date without the signed clause and scope")
    facts = {(h["code"], h["section"], h["page"]) for doc in items for h in doc["headings"]}
    if not {("sf_housing","101",3), ("sf_housing","603",4), ("sf_planning","206.10",11),
            ("sf_planning","334",24), ("sf_business","8",463)} <= facts:
        raise ValueError("Known page-specific anchors missing from the signed evidence")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    commands = p.add_subparsers(dest="action", required=True)
    commands.add_parser("check")
    c = commands.add_parser("capture")
    c.add_argument("pdf_folder", type=Path)
    c.add_argument("--output", required=True, type=Path)
    f = commands.add_parser("fetch")
    f.add_argument("pdf_folder", type=Path)
    l = commands.add_parser("lookup")
    l.add_argument("code")
    l.add_argument("section")
    a = p.parse_args()
    if a.action == "fetch":
        a.pdf_folder.mkdir(parents=True, exist_ok=True)
        rows = register()
        for key in SOURCES:
            _, result = fetch_one(rows[key], a.pdf_folder)
            print(key, result)
            if result != "saved":
                raise SystemExit(2)
        return
    if a.action == "capture":
        result = capture(a.pdf_folder)
        a.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    else:
        result = json.loads(OUTPUT.read_text())
        validate(result)
    if a.action == "lookup":
        matches = [(doc,h) for doc in result["documents"] for h in doc["headings"]
                   if (h["code"], h["section"]) == (a.code, a.section.upper())]
        if not matches:
            print("No printed heading candidate in these selected signed documents.")
            raise SystemExit(2)
        for doc, h in matches:
            print(f"{h['code']}:{h['section']} — {doc['enactment']}, Board file {doc['boardFile']}: "
                  f"{doc['sourceUrl']}#page={h['page']} (text layer line {h['textLayerLine']}; {h['kind']})")
        return
    counts = Counter(h["code"] for doc in result["documents"] for h in doc["headings"])
    print(f"Selected signed enactments: {len(SOURCES)} documents; {sum(counts.values())} printed heading candidates "
          f"{dict(sorted(counts.items()))}; 6 incorporation-by-reference locators.")


if __name__ == "__main__":
    main()
