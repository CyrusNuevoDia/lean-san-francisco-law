# Current publisher export

The City links to the [2026 S-97 edition at American Legal Publishing](https://codelibrary.amlegal.com/codes/san_francisco/latest/overview). The publisher's Download control provides an HTML export. The importer uses that export rather than a mirror or a scraper. It stores source locations, not the downloaded text.

## Check what the publisher exported

```sh
python3 tools/current_export.py check
python3 tools/current_export.py lookup sf_elections 515
```

The lookup points to [Municipal Elections Code section 515](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_elections/0-0-0-202). It uses the section's published destination and keeps the position where that destination appears in the exported file. A search can also take a destination identifier such as `rid-0-0-0-202`.

The committed snapshot covers five of the publisher's 19 root collections. It records 960 section destinations and 884 numbered heading identifiers.

| Collection | Section destinations | Numbered headings |
| --- | ---: | ---: |
| Campaign and Governmental Conduct | 281 | 258 |
| Municipal Elections | 103 | 87 |
| Environment | 303 | 287 |
| Park | 180 | 164 |
| Port | 93 | 88 |

The Elections export contains 103 section destinations: 80 numbered headings without a deletion marker, seven numbered headings with a deletion marker, and 16 annual amendment tables. These are different kinds of evidence. A numbered heading by itself doesn't establish that a rule applies, and an amendment table isn't a numbered provision. A missing lookup doesn't prove an item is absent from the law.

## Recreate the structural data

Use the [publisher's documented download controls](https://wayneco.us/ALPCodeLibrary_HELP.pdf#page=12) to save HTML. Keep the authorized export outside the checkout. Retain the capture date, visible edition, selected scope, and expected section-marker count. The command rejects incomplete HTML, duplicate destinations, a mismatch between marker and destination sets, and a count that differs from the receipt.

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
