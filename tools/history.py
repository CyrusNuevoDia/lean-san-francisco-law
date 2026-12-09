#!/usr/bin/env python3
"""Audit the City's older public Board ordinance indexes, separately from the Lean core."""
import argparse
from collections import Counter
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urljoin, urlparse

if __package__:
    from . import catalog as c
else:
    import catalog as c

ARCHIVE = "https://sfbos.archive.sf.gov/ordinances"
YEARS = range(1999, 2025)
DEFAULT = c.ROOT / "data" / "archive"
HOSTS = c.BOARD_PDF_HOSTS | {"www.sfbos.org", "www.sfgov.org", "sfgov.org"}


def archive_url(year):
    return f"{ARCHIVE}-{year}"


def digest(data):
    return hashlib.sha256(data).hexdigest()


NUMBER = re.compile(r"[oO]?(\d{1,4})-(\d{2})(?!\d)")
DOCUMENT_NUMBER = re.compile(r"/o(\d{1,4})-(\d{2})[._-]", re.I)
DATE_PREFIX = re.compile(r"\d{1,2}/\d{1,2}/\d{2,4}\b")


def normalized(value):
    hit = NUMBER.match(value)
    return f"{int(hit[1]):04d}-{hit[2]}" if hit else None


def document_number(value):
    hit = DOCUMENT_NUMBER.search(urlparse(value).path)
    return f"{int(hit[1]):04d}-{hit[2]}" if hit else None


def permits_source_document(value):
    parts = urlparse(value)
    return parts.scheme in {"http", "https"} and parts.netloc in HOSTS and parts.path.lower().endswith(".pdf")


def capture_year(raw, year):
    if year not in YEARS:
        raise c.InvalidData(f"not in the 1999–2024 historical series: {year}")
    html = raw.decode("utf-8")
    parser = c.Rows("tr", "td")
    parser.feed(html)
    rows = []
    for cells, links in parser.raw:
        # The source table displays File | Enactment | [Effective] | Title.
        # A PDF link naming an ordinance can reveal a shifted or malformed row.
        doc_pattern = re.compile(r"/o\d{1,4}-" + f"{year % 100:02}" + r"[._-]", re.I)
        number = normalized(cells[1]) if len(cells) > 1 else None
        pdf_links = [urljoin(archive_url(year), a) for a in links if urlparse(a).path.lower().endswith(".pdf")]
        if number is None and not any(doc_pattern.search(urlparse(a).path) for a in pdf_links):
            continue
        c.require(number is not None and len(cells) >= 3,
                  f"{year}: a likely ordinance row cannot be decoded: {cells[:2]}")
        c.require(all(map(permits_source_document, pdf_links)), f"{year}: unknown PDF authority: {pdf_links}")
        rows.append({
            "year": year,
            "position": len(rows) + 1,
            "enactment": number,
            "enactmentAsListed": cells[1],
            "fileAsListed": cells[0],
            "effectiveAsListed": "; ".join(cells[2:-1]) or (cells[2] if DATE_PREFIX.match(cells[2]) else None),
            "documents": pdf_links
        })
    c.require(len(rows) >= 100, f"{year}: too few historical rows, possible markup change")
    return rows


def year_stats(rows, year):
    counts = Counter(row["enactment"] for row in rows)
    return {
        "year": year,
        "url": archive_url(year),
        "rows": len(rows),
        "distinctEnactments": len(counts),
        "first": rows[0]["enactment"],
        "last": rows[-1]["enactment"],
        "repeatedEnactmentLabels": dict(sorted((k, v) for k, v in counts.items() if v > 1)),
        "nonstandardFileLabels": sum(not c.FILE_NO.fullmatch(r["fileAsListed"]) for r in rows),
        "missingEffectiveLabels": sum(r["effectiveAsListed"] is None for r in rows),
        "yearLabelMismatches": [r["position"] for r in rows if not r["enactment"].endswith(f"-{year % 100:02}")],
        "documentNumberMismatches": [
            r["position"] for r in rows if any(document_number(u) for u in r["documents"])
            and r["enactment"] not in {document_number(u) for u in r["documents"]}
        ],
        "missingDocumentLinks": sum(not r["documents"] for r in rows)
    }


def global_stats(rows):
    counts = Counter(row["enactment"] for row in rows)
    return {
        "rows": len(rows),
        "distinctPrintedEnactmentLabels": len(counts),
        "repeatedPrintedLabels": {
            number: [{"year": r["year"], "position": r["position"], "file": r["fileAsListed"]}
                     for r in rows if r["enactment"] == number]
            for number, count in sorted(counts.items()) if count > 1
        }
    }


def capture(source_dir, observed_on, dest):
    date.fromisoformat(observed_on)
    directory = (source_dir / "directory.html").read_bytes()
    listed = sorted({int(x) for x in re.findall(rb'href="/ordinances-(\d{4})"', directory)})
    c.require(set(range(1999, 2027)).issubset(listed), f"annual directory links drifted: {listed}")
    annual, complete = [], []
    for year in YEARS:
        raw = (source_dir / f"{year}.html").read_bytes()
        rows = capture_year(raw, year)
        annual.append(dict(year_stats(rows, year), sourceHtmlSha256=digest(raw)))
        complete.extend(rows)
    data = "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in complete).encode()
    manifest = {
        "source": ARCHIVE,
        "observedAt": observed_on,
        "directoryHtmlSha256": digest(directory),
        "directoryYears": listed,
        "includedYears": list(YEARS),
        "recordDataSha256": digest(data),
        "scope": "All displayed ordinance table rows from the City's public historical index for 1999–2024. This is index metadata, not confirmation of enactment or a full city law corpus.",
        "annual": annual,
        "totals": global_stats(complete)
    }
    verify_history(manifest, data)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "manifest.json").write_text(c.dump_json(manifest), encoding="utf-8")
    (dest / "ordinances.jsonl").write_bytes(data)
    return manifest, complete


def verify_history(manifest, data):
    c.require(manifest["source"] == ARCHIVE, "unexpected historical index authority")
    date.fromisoformat(manifest["observedAt"])
    c.require(set(range(1999, 2027)).issubset(manifest["directoryYears"]) and
              manifest["includedYears"] == list(YEARS), "wrong history scope")
    c.require(digest(data) == manifest["recordDataSha256"], "history record JSONL hash drift")
    c.require(bool(re.fullmatch(r"[0-9a-f]{64}", manifest["directoryHtmlSha256"])), "bad directory hash")
    records = [json.loads(line) for line in data.splitlines()]
    by_year = {}
    for row in records:
        year = row["year"]
        c.require(year in YEARS, f"unexpected history year {year}")
        c.require(c.ORD_NO.fullmatch(row["enactment"])
                  and normalized(row["enactmentAsListed"]) == row["enactment"],
                  f"bad historical ordinance label {row}")
        c.require(all(map(permits_source_document, row["documents"])), f"bad historic document links: {row}")
        by_year.setdefault(year, []).append(row)
    c.require(list(by_year) == list(YEARS) == [d["year"] for d in manifest["annual"]],
              "historical index year order or coverage drift")
    for info in manifest["annual"]:
        year = info["year"]
        rows = by_year[year]
        c.check_positions(rows, str(year))
        for key, value in year_stats(rows, year).items():
            c.require(info[key] == value, f"historical metadata drift in {year} {key}")
        c.require(bool(re.fullmatch(r"[0-9a-f]{64}", info["sourceHtmlSha256"])), "bad archive page hash")
    c.require(manifest["totals"] == global_stats(records), "historical totals drift")
    return records


def load():
    manifest = c.read_json(DEFAULT / "manifest.json")
    return manifest, verify_history(manifest, (DEFAULT / "ordinances.jsonl").read_bytes())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("check")
    sub.add_parser("stats")
    find = sub.add_parser("lookup")
    find.add_argument("key", help="a four-digit ordinance number and two-digit year, or printed Board file")
    refresh = sub.add_parser("capture")
    refresh.add_argument("source_dir", type=Path, help="folder with directory.html and YYYY.html public pages")
    refresh.add_argument("--observed-at", required=True)
    refresh.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    try:
        manifest, rows = capture(args.source_dir, args.observed_at, args.output) if args.command == "capture" else load()
        if args.command == "lookup":
            found = [r for r in rows if args.key in (r["enactment"], r["fileAsListed"])]
            if not found:
                print("Not found in these historical pages.", file=sys.stderr)
                return 2
            print(c.dump_json(found), end="")
        elif args.command == "stats":
            print(c.dump_json(manifest), end="")
        else:
            unique = manifest["totals"]["distinctPrintedEnactmentLabels"]
            print(f"Verified {len(rows):,} historical rows; {unique:,} distinct printed ordinance labels; 1999–2024.")
    except (c.InvalidData, OSError, ValueError, KeyError, TypeError) as err:
        print(f"history: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
