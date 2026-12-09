#!/usr/bin/env python3
"""Build the public findings report from frozen facts, not publisher body text."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re

from compile_law import PLANNING_CHAPTER

ROOT = Path(__file__).resolve().parents[1]
COVERAGE = ROOT / "data" / "coverage"
BODY = COVERAGE / "compiled-body-audit.json"
REPORT = ROOT / "AUDIT.md"
BODY_COUNTS = ("sectionHeaders", "unmarkedWithBody", "unmarkedWithoutBody", "markedNonBodyHeaders")
KEYS = ("collection", "selection", "sourceSha256", *BODY_COUNTS)
SHA256 = re.compile(r"[0-9a-f]{64}")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def encode(data):
    return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def expect(condition, detail):
    if not condition:
        raise ValueError(detail)


def export():
    return load(COVERAGE / "current-export.json")


def marker_pins(current):
    groups = [(s["collection"], s["selection"], s["sourceUrl"], s["sha256"], s["sectionMarkerCount"])
              for s in current["exports"]]
    p = PLANNING_CHAPTER
    groups.append((p["collection"], "bounded_chapter", p["sourceUrl"], p["sha256"], p["sectionMarkerCount"]))
    return {(code, scope): (url, sha, count) for code, scope, url, sha, count in groups}


def checked_body(body, current):
    expect(body["schema"] == 1 and SHA256.fullmatch(body["manifestSha256"]), "unrecognized body manifest")
    expected = marker_pins(current)
    seen = {}
    for r in body["sources"]:
        expect(set(r) == set(KEYS) | {"paragraphs", "tables", "shards"}, "unexpected body audit fields")
        key = (r["collection"], r["selection"])
        expect(key in expected and key not in seen, f"duplicate or unpinned body audit source: {key}")
        url, sha, count = expected[key]
        expect((r["sourceSha256"], r["sectionHeaders"]) == (sha, count), f"body/export receipt disagrees: {key}")
        numbers = (*BODY_COUNTS, "paragraphs", "tables", "shards")
        expect(all(type(r[k]) is int and r[k] >= 0 for k in numbers), f"invalid counts: {key}")
        expect(count == sum(r[k] for k in BODY_COUNTS[1:]), f"body counts do not partition headers: {key}")
        expect(r["shards"] > 0, f"no generated Lean shard: {key}")
        seen[key] = dict(r, sourceUrl=url)
    expect(seen.keys() == expected.keys(), "body audit does not cover all pinned full and bounded sources")
    for s in current["exports"]:
        r = seen[s["collection"], s["selection"]]
        unmarked = sum(row["status"] == "unmarked" for row in s["rows"])
        expect(r["unmarkedWithBody"] + r["unmarkedWithoutBody"] == unmarked,
               f"compiler status counts differ from published section index: {s['collection']}")
    return [seen[key] for key in sorted(seen)]


def body_projection(manifest_path):
    raw = manifest_path.read_bytes()
    manifest = json.loads(raw)
    expect(manifest["schema"] == 1 and manifest["generatedTextIsLocalOnly"] is True,
           "expected a local-only compiler manifest")
    rows = [dict({k: s[k] for k in KEYS}, paragraphs=s["blockKinds"].get("paragraph", 0),
                 tables=s["blockKinds"].get("table", 0), shards=len(s["shards"]))
            for s in manifest["sources"]]
    result = {"schema": 1, "manifestSha256": hashlib.sha256(raw).hexdigest(),
              "sources": sorted(rows, key=lambda r: (r["collection"], r["selection"]))}
    checked_body(result, export())
    return result


def find(current, body, observed, recent, claims, register, signed, editions):
    body_rows = checked_body(body, current)
    by_number = {r["enactment"]: r for r in register["entries"]}
    by_file = {r["file"]: r for r in register["entries"]}
    housing = next(r for r in claims if r["id"] == "housing-2025-overview")
    amendment_table = next(r for r in claims if r["id"] == "housing-2025-amendment-table")
    actual = by_file[housing["file"]]
    other = by_number[housing["publishedNumber"]]
    recent_by_number = {r["enactment"]: r for r in recent["documents"]}
    housing_signed = recent_by_number[actual["enactment"]]
    expect((actual["enactment"], actual["file"], actual["effectiveDate"]) ==
           (housing_signed["enactment"], housing_signed["boardFile"], housing_signed["boardRegisterEffectiveDate"])
           and actual["document"] == housing_signed["sourceUrl"], "Housing signed/register source pairing changed")
    expect((actual["enactment"], actual["file"]) ==
           (amendment_table["publishedNumber"], amendment_table["file"]), "Housing amendment table no longer corroborates")
    expect(other["file"] != actual["file"], "Housing number conflict is no longer present")

    z = observed["familyZoning"]
    zs = recent_by_number[z["enactment"]]
    zregister = by_number[z["enactment"]]
    znoncoastal = next(c for c in zs["operativeClauses"] if c["scope"] == z["scope"])
    zcoastal = next(c for c in zs["operativeClauses"] if c["scope"] != z["scope"])
    expect(z["file"] == zs["boardFile"] == zregister["file"]
           and z["comprehensiveList"]["effectiveDate"] == zregister["effectiveDate"]
           and SHA256.fullmatch(z["comprehensiveList"]["captureSha256"]), "Family Zoning source pairing changed")
    expect(z["comprehensiveList"]["operativeDate"] != znoncoastal["operativeDate"]
           == z["planningReference"]["operativeDate"], "Family Zoning operative-date conflict changed")
    expect(zcoastal["operativeDate"] is None, "a coastal operative date now requires independent review")

    ids = {kind: [] for kind in ("heading_and_anchor_disagree", "namespaced_building_anchor")}
    for s in current["exports"]:
        for row in s["rows"]:
            kind = row["identifierEvidence"]
            if kind in ids:
                ids[kind].append(dict({k: row[k] for k in (
                    "printedSection", "candidateAnchorIdentifiers", "status", "anchor", "url", "htmlLine",
                    "htmlColumn")}, collection=s["collection"], sourceSha256=s["sha256"],
                    **({"buildingCodeScope": row["buildingCodeScope"]} if "buildingCodeScope" in row else {})))
    aliases = ids["namespaced_building_anchor"]
    housing503 = next(r for r in aliases if r["buildingCodeScope"] == "bic:housing"
                      and r["printedSection"] == "503")
    signed503 = next(r for r in signed["entries"] if r["enactment"] == "0234-26")
    change = next(r for r in signed503["bodyAmendmentCandidates"]
                  if r["code"] == "sf_housing" and r["section"] == "503")
    title503 = next(r for r in editions["pages"] if r["scope"] == "bic:housing")
    title_date = next(r for r in title503["observations"] if r["number"] == signed503["enactment"].lstrip("0"))
    expect(signed503["effectiveDate"] == title_date["effectiveDateAsPublished"], "Housing §503 dates changed")

    def summary(selection):
        return {k: sum(s[k] for s in body_rows if s["selection"] == selection)
                for k in (*BODY_COUNTS, "paragraphs", "tables", "shards")}

    return {
        "edition": current["edition"], "observedAt": observed["observedAt"],
        "confirmedSourceDisagreements": [
            {"id": "housing-ordinance-pair", "classification": "confirmed_source_disagreement",
             "observed": housing, "supportingPublisherTable": amendment_table,
             "boardRecord": actual, "otherOrdinance": other, "boardRegisterUrl": register["source"]["url"]},
            {"id": "family-zoning-operative-date", "classification": "confirmed_source_disagreement",
             "observed": z, "signedNoncoastalClause": znoncoastal, "signedCoastalClause": zcoastal,
             "signedUrl": zs["sourceUrl"], "boardRecord": zregister},
        ],
        "scopeAndDateChecks": [
            {"id": "housing-effective-v-operative", "classification": "distinct_date_fields",
             "boardEffectiveDate": actual["effectiveDate"], "operativeClause": housing_signed["operativeClauses"][0],
             "signedUrl": actual["document"]},
            {"id": "housing-503-cutoff", "classification": "corroborated_not_a_disagreement",
             "publishedTitle": title503["sourceUrl"], "publishedProvision": housing503,
             "boardEffectiveDate": signed503["effectiveDate"], "signedUrl": signed503["document"],
             "signedFile": signed503["file"], "signedPage": change["page"]},
        ],
        "potentialIdentifierIssues": {"classification": "potential_citation_issue",
                                      "rows": ids["heading_and_anchor_disagree"]},
        "recognizedBuildingAliases": {"classification": "not_an_error", "rows": aliases},
        "coverage": {"classification": "local_coverage_or_parser_follow_up",
                     "fullCollectionCount": len(current["exports"]),
                     "missingFullCollections": current["missingCollections"],
                     "manifestSha256": body["manifestSha256"], "sources": body_rows,
                     "full": summary("entire_collection"), "bounded": summary("bounded_chapter")},
    }


def findings():
    registry = ROOT / "data" / "snapshots" / "ordinances-2025.json"
    return find(export(), load(BODY), load(COVERAGE / "audit-observations.json"),
                load(COVERAGE / "recent-enactments.json"), load(ROOT / "data" / "sections.json")["publisherClaims"],
                load(registry), load(COVERAGE / "signed-2026.json"), load(ROOT / "data" / "edition-notices.json"))


def render(report):
    housing, zoning = report["confirmedSourceDisagreements"]
    housing_dates, section = report["scopeAndDateChecks"]
    observed = housing["observed"]
    correct, other = housing["boardRecord"], housing["otherOrdinance"]
    z = zoning["observed"]
    potential = report["potentialIdentifierIssues"]["rows"]
    aliases = report["recognizedBuildingAliases"]["rows"]
    coverage = report["coverage"]
    full, bounded = coverage["full"], coverage["bounded"]
    return f"""# San Francisco code audit

Edition **{report["edition"]}**, observed **{report["observedAt"]}**. This is a finding log about the sources we checked, not a ruling about the law. A confirmed source disagreement, a possible citation issue, and a parser gap are different findings. None of the rows below claim a contradiction in the law. See the [proof contract and adversarial checks](docs/SEMANTIC-AUDIT.md).

## Confirmed source disagreements

| Finding | What disagrees | What to cite |
| --- | --- | --- |
| Housing ordinance attribution | [Publisher overview]({observed["source"]}) pairs Ordinance `{observed["publishedNumber"].lstrip("0")}` with Board file `{observed["file"]}`. [Ordinance {other["enactment"].lstrip("0")}]({other["document"]}) actually belongs to file `{other["file"]}`. | The [signed Housing ordinance]({correct["document"]}), [Board register]({housing["boardRegisterUrl"]}), and [publisher's Building Inspection amendment table]({housing["supportingPublisherTable"]["source"]}) agree on `{correct["enactment"].lstrip("0")} / {correct["file"]}`. |
| Family Zoning operative date | For `{z["enactment"].lstrip("0")} / {z["file"]}`, the [Comprehensive Ordinance List]({z["comprehensiveList"]["url"]}) gives `{z["comprehensiveList"]["operativeDate"]}` as the noncoastal operative date. The [Planning Code reference table]({z["planningReference"]["url"]}) gives `{z["planningReference"]["operativeDate"]}` for that same scope. | [Signed §§17–18]({zoning["signedUrl"]}#page={zoning["signedNoncoastalClause"]["pages"][0]}) support `{zoning["signedNoncoastalClause"]["operativeDate"]}` **outside the Coastal Zone Permit Area**. The signed condition for the Coastal Zone is separate; this audit does not resolve its date. |

## Dates and editions that are not disagreements

- **Housing effective and operative dates.** The Board register lists `{housing_dates["boardEffectiveDate"]}` as the effective date of `{correct["enactment"].lstrip("0")}`. Its [signed triennial clause]({housing_dates["signedUrl"]}#page={housing_dates["operativeClause"]["pages"][-1]}) gives `{housing_dates["operativeClause"]["operativeDate"]}` as the operative date. Neither replaces the other.
- **Housing §503.** The [Housing-specific title page]({section["publishedTitle"]}) points to Ordinance `234-26`, effective `{section["boardEffectiveDate"]}`. Its [signed amendment]({section["signedUrl"]}#page={section["signedPage"]}) expressly revises §503. The [current captured section]({section["publishedProvision"]["url"]}) includes the revised dimensions. This is a scope/date check, not a discrepancy; the general overview cutoff belongs to a different scope. Use the signed amendment and dated section before relying on an older excerpt.

## Possible citation issues ({len(potential)})

These headings and numeric anchors disagree in the pinned publisher downloads. They remain separate candidates until the signed enactment or another independently verified record resolves them. A live page may change. In the Police example, the [article index](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_police/0-0-0-4326) also says `1074.17`; that corroborates the anchor, not the law. Deleted-as-marked rows are not counted as operative law.

| Collection | Printed heading | Numeric anchor candidate | Publisher marker |
| --- | --- | --- | --- |
""" + "".join(
        f'| {r["collection"]} | [`{r["printedSection"]}`]({r["url"]}) | '
        f'`{" / ".join(r["candidateAnchorIdentifiers"])}` | {r["status"].replace("_", " ")} |\n'
        for r in potential
    ) + f"""
**Not counted as errors:** {len(aliases)} Building Inspection namespace aliases. [Housing §503]({section["publishedProvision"]["url"]}) and its publisher alias `H503` identify the same captured destination under the Housing subcode.

## Body coverage and open work

| Scope | Headers | Unmarked with body | Unmarked without recognized body | Marked non-body |
| --- | ---: | ---: | ---: | ---: |
| {coverage["fullCollectionCount"]} whole collections | {full["sectionHeaders"]:,} | {full["unmarkedWithBody"]:,} | {full["unmarkedWithoutBody"]:,} | {full["markedNonBodyHeaders"]:,} |
| [Planning Article 1.7 only]({PLANNING_CHAPTER["sourceUrl"]}) | {bounded["sectionHeaders"]:,} | {bounded["unmarkedWithBody"]:,} | {bounded["unmarkedWithoutBody"]:,} | {bounded["markedNonBodyHeaders"]:,} |

“Without recognized body” means the compiler recognized no substantive body blocks. It does **not** mean the provision has no text or was repealed. For follow-up, open the original export, check whether the display uses a different markup shape, and compare any replacement to a signed enactment. The marked group is accounted for separately. The bounded Planning capture is not the full Planning Code. The Comprehensive Ordinance List is an auxiliary table, and [Zoning Maps](docs/ZONING-MAP.md) is a separate spatial inventory. Neither is a missing collection of parsed prose.

## Reproduce

- `python3 tools/audit_findings.py json` emits source-linked findings, positions and SHA-256 pins, all {len(aliases)} aliases, and counts for each collection. `python3 tools/audit_findings.py check` checks this page against those inputs.
- `lake exe sf-law audit` checks the modeled identity case in Lean. The broader log contains both human source observations and automated parser comparisons. Lean does not adjudicate those observations.
- To check the actual bodies privately, follow [Compile the law](docs/COMPILE-LAW.md). After compiling the full and bounded inputs, pass the generated manifest to `python3 tools/audit_findings.py refresh-body path/to/manifest.json`. That command projects only counts and hashes. Re-run `generate` and review the diff; don't add the raw files or Lean body shards to Git.
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("json", "check", "generate", "refresh-body"))
    parser.add_argument("manifest", type=Path, nargs="?")
    args = parser.parse_args()
    if (args.command == "refresh-body") != (args.manifest is not None):
        parser.error("refresh-body needs exactly one local compiler manifest")
    try:
        if args.command == "refresh-body":
            BODY.write_text(encode(body_projection(args.manifest)), encoding="utf-8")
            return
        report = findings()
        if args.command == "json":
            print(encode(report), end="")
        elif args.command == "generate":
            REPORT.write_text(render(report), encoding="utf-8")
        else:
            expect(REPORT.read_text(encoding="utf-8") == render(report), "stale AUDIT.md; run generate")
            print("Audit findings match frozen source facts and compiler coverage counts.")
    except (KeyError, OSError, StopIteration, ValueError) as e:
        parser.exit(1, f"audit: {e}\n")


if __name__ == "__main__":
    main()
