# Current publisher export

The City links to the [2026 S-97 edition at American Legal Publishing](https://codelibrary.amlegal.com/codes/san_francisco/latest/overview). The publisher's Download control provides an HTML export. The importer uses that export rather than a mirror or a scraper. It stores source locations, not the downloaded text.

## Check what the publisher exported

```sh
python3 tools/current_export.py check
python3 tools/current_export.py lookup sf_elections 515
```

The lookup points to [Municipal Elections Code section 515](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_elections/0-0-0-202). It uses the section's published destination and keeps the position where that destination appears in the exported file. A search can also take a destination identifier such as `rid-0-0-0-202`.

The committed snapshot covers 16 of the publisher's 19 root collections. It records 10,720 section destinations and 10,475 numbered heading identifiers. A number comes from the displayed heading or the publisher's numeric anchor, which the index records separately.

| Collection | Section destinations | Numbered headings |
| --- | ---: | ---: |
| Administrative | 3,382 | 3,357 |
| Building Inspection Commission | 390 | 387 |
| Business and Tax Regulations | 729 | 713 |
| Campaign and Governmental Conduct | 281 | 258 |
| Charter | 414 | 410 |
| Municipal Elections | 103 | 87 |
| Environment | 303 | 287 |
| Fire | 67 | 66 |
| Health | 1,201 | 1,177 |
| Labor and Employment | 336 | 335 |
| Park | 180 | 164 |
| Police | 1,678 | 1,647 |
| Port | 93 | 88 |
| Public Works | 1,034 | 1,018 |
| Subdivision | 324 | 308 |
| Transportation | 205 | 173 |

The three roots excluded from the full code-section export count are Comprehensive Ordinance List, Planning, and Zoning Maps:

- The full [Comprehensive Ordinance List](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_ordtable/0-0-0-2) was downloaded as an auxiliary table. It contains no ordinary section markers; its table rows aren't provisions and don't enter the section count.
- The [Planning Code Article 1.7 Compliance](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_planning/0-0-0-44218) download contains 41 paired section destinations. The rest of Planning isn't represented by that file, so these destinations don't enter the full-collection count.
- Zoning Maps is an official pointer with a [separate spatial inventory](ZONING-MAP.md), not a code-text export.

The auxiliary and bounded Planning source files are retained locally with receipts, outside Git.

Fourteen numbered headings disagree with their anchor labels in the raw export. For example, the Police Code [destination 4427](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_police/0-0-0-4427) prints `1047.17`; the numeric heading anchor and [article index](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_police/0-0-0-4326) say `1074.17`. Looking up either label points to the same record and shows the difference. The repository doesn't pick a replacement number. Health's numbered `level-Section` elements are included; its distinct `level-SubSection` elements aren't part of this denominator.

The Building Inspection export contains the seven local subcodes. The importer verifies their root destinations against the [separate edition notices](EDITIONS.md). It keeps 325 publisher namespaced anchor labels next to their printed identifiers. For example, Building Code `101A` has the publisher alias `B101A`. These labels don't change the printed provisions. Unmatched labels remain unresolved, and the captured local edition excludes incorporated state and model-code text. The section count also excludes the publisher's special-purpose nonordinary markers.

The Elections export contains 103 section destinations: 80 numbered headings without a deletion marker, seven numbered headings with a deletion marker, and 16 annual amendment tables. These are different kinds of evidence. A numbered heading by itself doesn't establish that a rule applies, and an amendment table isn't a numbered provision. A missing lookup doesn't prove an item is absent from the law. The Charter capture doesn't determine when November 2026 amendments took effect; the [City Attorney's memorandum](https://media.api.sf.gov/documents/Memo_re_Impacts_of_Charter_Amendments_in_Propositions_A_E_and_F.pdf#page=1) treats Secretary of State filing as separate from the election result.

## Recreate the structural data

Use the [reusable browser capture prompt](../prompts/capture-sf-publisher-exports.md) and the [publisher's documented download controls](https://wayneco.us/ALPCodeLibrary_HELP.pdf#page=12). Retain the capture date, visible edition, selected scope, and expected section-marker count. The local capture script never connects to the publisher. It refuses to write when Git doesn't ignore the storage area or any raw capture is tracked.

If you saved the complete Elections collection on December 9, 2026, adopt it with a receipt:

```sh
python3 tools/capture_exports.py sources
python3 tools/capture_exports.py guard
python3 tools/capture_exports.py adopt /path/to/elections.html \
  --collection sf_elections --edition '2026 S-97' --observed-at 2026-12-09 \
  --selection entire_collection --expected-section-markers 103 \
  --source-url https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_elections/0-0-0-2
python3 tools/capture_exports.py replay --output /tmp/sf-current-export.json
python3 tools/capture_exports.py verify
```

The `adopt` command keeps the exact bytes and a receipt under the Git-ignored `.source-captures/` directory. The receipt records the official source URL, edition, observation date, selection scope, byte count, marker count, and SHA-256. Use `--selection bounded_chapter` and the exact chapter URL for a partial download. Use `--selection auxiliary_export` for the full Ordinance List table or Zoning Maps pointer if it has zero ordinary section markers. Neither selection enters the full code-section count. Replay uses the most recently observed whole collection per root. If two different whole exports have the same date, it stops rather than choosing one. After you adopt all exports represented in the repository, the `verify` command compares your replay to the committed structural data.

The importer rejects incomplete HTML, duplicate destinations, a mismatch between marker and destination sets, and a count that differs from the receipt.

Inspect a raw input without printing its legal text:

```sh
python3 tools/current_export.py inspect /path/to/authorized/elections.html
```

For one file, the receipt has this shape. Set the values to match the source and the edition recorded in the navigation snapshot:

```json
{
  "edition": "2026 S-97",
  "observedAt": "2026-12-09",
  "exports": [
    {
      "collection": "sf_elections",
      "input": "elections.html",
      "selection": "entire_collection",
      "expectedSectionMarkers": 103
    }
  ]
}
```

Run the importer with the output outside the checkout, then compare:

```sh
python3 tools/current_export.py capture /path/to/authorized /path/to/receipt.json \
  --output /tmp/sf-current-export.json
cmp data/coverage/current-export.json /tmp/sf-current-export.json
python3 tools/current_export_lean.py check
```

For a single collection, its stylesheet identifies the source. For a bundled download, list each selected collection with the same input name. The importer checks the stylesheet set and matches each collection's root anchor and heading before assigning destinations to the collection. Each publisher marker must have a corresponding section element in the same collection. The importer reads the identifier from the numbered heading or its numeric heading anchor, keeps printed markers, and distinguishes both from unnumbered destinations. It doesn't store heading text, provision bodies, display styles, or annotation data. Source hashes identify the exact HTML bytes.

The edition name comes from the publisher's page at capture, not from the HTML asset URL. The structural checks don't prove that the publisher exported every operative rule, captured every separately published source, or resolved effective-date and transition clauses. [Current sources and remaining gaps](CURRENT-SOURCES.md) explains where to check those distinctions.
