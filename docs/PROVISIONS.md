# Provision-level coverage and effective-date checks

## What is and is not covered

**Current:** the pinned 2026 S-97 navigation contains 19 root collections and 657
navigation rows. [Edition notices](EDITIONS.md) account for all 19 current root
pages plus seven Building Inspection Commission (BIC) sub-code title pages.
The designated publisher's public indexed observations support those keys and claims, not full current provision
texts; its direct automated endpoint denied access. This project did not
circumvent that gate or substitute unverified mirror text.

**Current signed evidence:** every Board PDF linked by the frozen
[2026 register](https://www.sf.gov/ordinances-2026) was downloaded once and
hash-pinned as an input. Full PDF bytes and OCR prose are not checked in.
The evidence projects the enacted-number/Board-file header, approval
register's reported effective date, caption code names, and a deliberately
narrow body grammar for clauses of the form *Code is hereby amended by
revising Section N*. Body candidates have a page and normalized text offset.
The full PDF can contain different grammar, policy references, codification
instructions, multipart schedules, or unincorporated attachments. This is
not a complete list of changed sections. Caption mentions are not amendments.
The archived 1999–2025 enactment register remains a separate listing layer;
the signed-PDF pass does not represent it as ingested full text. A separate
[pass on selected enactments operative in 2026](CURRENT-SOURCES.md) adds
signed Housing and Family Zoning locators without changing this distinction.

**Historical:** all 18 text exports at the City's
[Open Law commit 5ee8e11](https://github.com/SFMOCI/openlaw/tree/5ee8e116836a4b302b4159d8f8fe1d84afae81ab)
are accounted for. They date to the April 2014 export, with individual legal
edition dates varying by volume. They are not the 2026 current text. A
registered source row includes an exact file SHA-256, URL, detected encoding,
line count and scan boundaries. The ordinance-table and zoning-map exports
are inventoried as auxiliary rather than counted as provision bodies. The
historical BIC book is divided into its six published subcodes; Labor and
Employment and Existing Building are not standalone sources in this export.
Bare BIC/Fire numbers are **local heading candidates** in selected amendment
volumes, not a reconstructed California or model building code. Ordinary
ordinances, ballot measures, uncodified/enacted measures, separate interim
zoning controls, state/federal law and judicial interpretations are not the
same data layer. [SF Planning lists interim zoning controls separately](https://sfplanning.org/interim-controls).

This is not an official copy of the Municipal Codes of San Francisco and should not be relied upon for legal or other official purposes. Please refer to the Official Codes hosted by American Legal Publishing for the verified and official codes. [Current official codifier](https://codelibrary.amlegal.com/codes/san_francisco/latest/overview) · [City Open Law notice](https://github.com/SFMOCI/openlaw/blob/5ee8e116836a4b302b4159d8f8fe1d84afae81ab/Notice.md).

## How the index works

- A historical row records code group, printed identifier, observed context
  (e.g. appendix, chapter, article, division), source file and line. A
  line-qualified key never silently merges duplicate printed identifiers.
  Case, typography, bracketed headings, annex identifiers and ordinary
  numbering are handled explicitly. Editorial interpretations, concatenated
  mixed-case TOCs and amendment-table tail matter are outside the body scanner.
- Each explicit section-like citation is retained with a source line and
  column, a code qualifier if recognizable, and a disposition. Exact-ID
  and base-section-only results are distinct. A base-section hit does **not**
  validate the parenthesized subsection. Code-less references, multiple
  targets, outside-corpus references and no-hit candidates are separate.
  A no-hit candidate can reflect OCR, formatting, history or edition gaps;
  it does not establish a defect in the law. Ranges and prose references
  are not fully interpreted.
- An independently parsed mixed-case TOC inventory is used as a second
  witness against body headings, keyed by file and identifier. The unmapped
  candidates stay listed with their TOC lines. This check applies only where
  the export has extractable multi-entry TOCs; it is not an estimate of
  province-wide/City-wide legal completeness. Hand-read fixtures include
  earliest/late, bracketed, multi-version, technical code, external and
  unresolved cases.
- PDFs are hashed before extraction. The normal OCR fallback operates only
  on up to the first three pages lacking a readable text-layer header;
  verify names/numbers against separate Board rows. OCR agreement remains
  separately attributable. The source-link-only base is always preserved if
  both OCR and the text layer fail. No ordinance prose moves into Git.

All 251 first-page identifier pairs were reconciled against the separate
Board register: 221 text-layer matches, 29 OCR matches and one directly
inspected correction to an OCR misread. The OCR proposed 0938-26 for
Board file 251004; the [signed first-page image](https://media.api.sf.gov/documents/o0038-26.pdf#page=1)
clearly prints 038-26. The fixture preserves both reads and is keyed to
the PDF SHA-256, not a blanket digit substitution. This is not a source
conflict. It is the reason extraction evidence and legal records are
separate artifacts.

## Two demonstrations that defeat naive link checks

1. Historical [Charter §16.108, earlier printed row](https://github.com/SFMOCI/openlaw/blob/5ee8e116836a4b302b4159d8f8fe1d84afae81ab/Charter_sf.txt#L1480)
   and [later row](https://github.com/SFMOCI/openlaw/blob/5ee8e116836a4b302b4159d8f8fe1d84afae81ab/Charter_sf.txt#L1495)
   have the **same** identifier. Their printed annotations say “through June
   30, 2001” and “effective July 1, 2001.” A raw incoming reference remains
   ambiguous; Lean checks which of these frozen readbacks applies to the
   two boundary days, without pronouncing collective legal validity.
2. The general [S-97 overview](https://codelibrary.amlegal.com/codes/san_francisco/latest/overview)
   calls the Housing Code current through the 2025 update, printing the
   unrelated number 235-25 for Board file 250975. Two later signed amendments
   are separately evidenced: [92-26 §2, page 2](https://media.api.sf.gov/documents/o0092-26.pdf#page=2)
   amends Housing §604, with June 15, 2026 Board effective date; [234-26
   §2, page 2](https://media.api.sf.gov/documents/o0234-26.pdf#page=2) amends
   Housing §503 with December 5 Board effective date. The [Housing title page](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_building/0-0-0-52855)
   and [amendment table](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_building/0-0-0-55048)
   agree with the later December 5 date. Lean checks as-of December 4/5 and
   distinguishes the two coverage headlines. **This does not show any stale
   consolidated section text.**

## Reproduce

Offline (no PDF tools needed for verification):

    ./tools/verify.sh
    python3 tools/provisions.py lookup sf_admin 67.7
    python3 tools/provisions.py where-used sf_charter 16.108
    python3 tools/provisions.py check
    python3 tools/historical_lean.py check
    python3 tools/signed.py check
    lake exe sf-law coverage

Detailed output is in the historical manifest and separate JSONL files,
and in the signed evidence table. The Python validators check all those rows. The 68 generated Lean shards
also contain **all 13,645 heading candidates**, with checked group scope,
nonempty identifiers, strictly increasing in-range source lines, nonoverlap
across shards and aggregate counts. They link all 3,439 independently
classified one-target candidates and every witness for 71 ambiguous
references to actual typed target headings: Lean checks their group,
printed-ID versus base-section relation and positive printed locators.
It does not prove parser completeness, recover the missing subsections or
interpret 251 ordinances. The Python validator separately recomputes
match uniqueness and unresolved classifications against the full data.
The build also checks the selected temporal certificates and rule models.

Independent replay from exact source bytes (re-downloads may have changed):

    git clone https://github.com/SFMOCI/openlaw.git /tmp/openlaw-raw
    git -C /tmp/openlaw-raw checkout 5ee8e116836a4b302b4159d8f8fe1d84afae81ab
    python3 tools/provisions.py capture /tmp/openlaw-raw --output /tmp/sf-historical-review
    diff -r data/historical-provisions /tmp/sf-historical-review
    python3 tools/signed.py fetch /tmp/sf-ordinance-pdfs
    python3 tools/signed.py capture /tmp/sf-ordinance-pdfs --output /tmp/sf-signed-review.json
    cmp data/coverage/signed-2026.json /tmp/sf-signed-review.json

Replay of PDFs uses Poppler (pdftotext, pdftoppm) and Tesseract English OCR.
Tools and city files can change; inspect differences, never silently replace
the pinned bytes with a new edition. The checked-in compiled facts are
regenerable with `python3 tools/coverage_cases.py generate` and
`python3 tools/historical_lean.py generate`, and verified offline.
