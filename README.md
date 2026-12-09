# Lean San Francisco Law

This is an independent research project, not an official City publication or legal advice.

[Read the audit findings](AUDIT.md): two confirmed disagreements between sources, 14 unresolved heading and anchor mismatches, and where body coverage stops.

An election digest of 301 words can meet San Francisco's word limit if the committee determines a longer digest is required. That exception does not excuse sending the digest 84 days before the election. Run `lake exe sf-law case digest 301 84 required` to see both results.

The project distinguishes three steps. The index locates the section. The body compiler turns its downloaded text and clause structure into Lean values on your computer. A separate executable rule models what selected clauses do with specific facts. See [compile the law](docs/COMPILE-LAW.md) for the source and commands.

If you see a law cited by number, you also need to know which document that number points to and whether the rule applied on the date you care about.

Take Board file `250975`. The publisher's overview calls it Ordinance `235-25`. The signed Housing Code ordinance and the Board register both say `232-25`. Ordinance `235-25` exists, but it belongs to file `251080`. Checking that an ordinance number exists would miss the error. Checking the number and file together finds it.

There's a second distinction. The Board lists December 22, 2025, as the effective date for `232-25`. The signed ordinance says its changes become operative on January 1, 2026. You can't use one date in place of the other. [See the source trail](SOURCES.md#housing-overview-mismatch) and [read the signed date clause](https://sfbos.archive.sf.gov/sites/default/files/o0232-25.pdf#page=18).

The audit records source links and dates. Lean independently checks selected structural claims against those pinned records. The body compiler and executable examples use the same source locations without treating them as legal advice.

## What is actually proved?

**Text is data.** The body compiler preserves text and clause structure in
Lean values. A successful build does not certify meaning, extraction
completeness, or currency. **A source discrepancy is not a legal
contradiction.** The audit compares pinned records, and citation candidates
still require review. **A semantic proof is conditional.** The kernel checks
a stated result over an explicit interpretation and facts, not whether the
interpretation is authoritative.

[Read the proof contract and run the adversarial checks](docs/SEMANTIC-AUDIT.md).

## Try the example

Install [Lean through elan](https://lean-lang.org/install/) and Python 3.10 or later, then run these commands from the repository root:

```sh
lake exe sf-law lookup 250975
python3 tools/audit_findings.py check
python3 tools/recent.py lookup sf_housing 603
lake exe sf-law coverage
./tools/verify.sh
```

`lookup 250975` returns ordinance `0232-25`. `audit_findings.py check` checks the published findings against their recorded inputs. The Housing lookup points to section 603 on page 4 of the signed ordinance, and `coverage` separates publisher claims from signed amendments. The final command validates the data, runs the tests, builds the project, and checks which axioms the proofs use. Once you have the pinned Lean toolchain, verification works offline.

## What you can look up

| Source | What's indexed |
| --- | --- |
| [City's historical code export](docs/PROVISIONS.md) | 13,645 heading candidates from all 18 files in the pinned 2014 export. The index classifies 22,144 citation candidates. |
| [Board ordinance registers](SOURCES.md#historical-board-archives) | 7,823 records from 1999 through 2026. The audit checks identifier pairs against all 251 signed PDFs in the archived 2026 register. |
| [Signed 2025 enactments](docs/CURRENT-SOURCES.md) | 152 printed heading locators from Housing and Family Zoning amendments, plus six Building Inspection code adoption records that point to outside attachments. |
| [Publisher's 2026 S-97 catalogue](docs/EDITIONS.md) | 657 navigation records across 19 collections and 30 edition notices across 26 title pages. |
| [Zoning Maps source inventory](docs/ZONING-MAP.md) | The six map categories, their eight linked spatial layers, and the code sheet index. |
| [Current publisher export](docs/CURRENT-EXPORT.md) | 10,720 section destinations from 16 of 19 collections, captured with the official Download control. The export guide lists the covered collections and the remaining gaps. |

For an older version of a rule, look up its group and section number. To see what pointed to that rule in the 2014 export, use `where-used`:

```sh
python3 tools/provisions.py lookup sf_transportation 1124
python3 tools/provisions.py where-used sf_charter 16.108
python3 tools/history.py lookup 0170-10
python3 tools/recent.py lookup sf_planning 206.10
python3 tools/current_export.py lookup sf_elections 515
```

The historical Charter prints section 16.108 twice, with different operative windows. The index keeps both source lines. A match to a base section doesn't prove that a particular subsection appears in the source. A missing result means the index didn't find a record within its stated scope.

## Capture the official exports again

Use the [reusable publisher capture prompt](prompts/capture-sf-publisher-exports.md) for the browser steps. The publisher's Download panel prepares files in the background. Wait for the completed download and retain the original HTML locally.

Run `python3 tools/capture_exports.py sources` to see the official links and `python3 tools/capture_exports.py guard` to check that raw paths stay ignored by Git. The [capture and replay guide](docs/CURRENT-EXPORT.md) shows how to adopt a local HTML file and reproduce the checked-in index. The script never contacts the publisher. To compile the body text into local Lean terms, run `python3 tools/compile_law.py check --include-planning-article-1-7` after adopting the pinned downloads.

## What Lean checks

The tools extract identifiers and locations from published sources. The generated Lean data holds each historical heading beside the candidate references to that heading. Lean checks that heading records fall inside the right source range, that target identifiers agree, and that a match to a base section isn't counted as an exact subsection match.

Lean checks those statements about the data. It also type-checks the locally generated section bodies and proves properties of the selected executable rules. It doesn't check that a parser found every rule or that an interpretation is correct. For the verification commands, source boundaries, and update steps, see [coverage and reproduction](docs/PROVISIONS.md) and [contributor instructions](AGENTS.md).

## What the repository doesn't contain

The City links to [American Legal Publishing's official edition](https://codelibrary.amlegal.com/codes/san_francisco/latest/overview). Git keeps structural data from the publisher's Download control, not the exported legal text or the compiled full-text terms. Both stay in your ignored local capture area. The Charter, code volumes, amendment tables, and maps play different roles. Use [current sources and remaining gaps](docs/CURRENT-SOURCES.md) to find the right one.

Use the repository to find the record and check its dates. For an official or legal purpose, verify the text and the correct edition against the original source. See [provenance and rights](NOTICE.md).

[Lean Montréal Law](https://github.com/hristovassilev/lean-montreal-law) and [Lean Canadian Law](https://github.com/richardsondx/lean-canadian-law) informed the audit design. This repository doesn't reuse their code or data.
