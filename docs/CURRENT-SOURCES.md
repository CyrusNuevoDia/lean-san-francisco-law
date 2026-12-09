# Sources for current provisions

A title page tells you what edition the publisher says it covers. A signed ordinance tells you what the Board enacted. To know what's in the consolidated code, you also need the base text and every applicable revision. These sources answer different questions.

## What the signed documents add

The [2025 Board register](https://sfbos.archive.sf.gov/ordinances-2025) links eight signed ordinances in this pass. Their first pages confirm all eight register file-and-ordinance pairs. The replay reads the text layer, pins each PDF's SHA-256 digest, and records page and extracted line position without retaining the text.

| Source | Evidence kept |
| --- | --- |
| Housing Code triennial update, [232-25, file 250975](https://sfbos.archive.sf.gov/sites/default/files/o0232-25.pdf) | 19 printed section-heading candidates. The Board lists December 22, 2025, as the effective date. The signed clause on pages 17–18 supplies the January 1, 2026, operative date. |
| Family Zoning Plan, [245-25, file 250701](https://sfbos.archive.sf.gov/sites/default/files/o0245-25.pdf) | 132 Planning Code heading candidates and one Business and Tax Regulations Code heading candidate in the signed 471-page ordinance. Section 206.10 appears on page 11, section 334 on page 24, and Business and Tax Regulations Code section 8 on page 463. |
| Local Building Inspection code adoption, ordinances 226-25 through 231-25 | Six incorporation-by-reference locators covering Plumbing, Mechanical, Electrical, Green Building, Existing Building, and Building. These signed texts point to Board-file attachments for the local amendments. They do not include those amendment bodies. |

For the Family Zoning Plan, section 17 links the operative date outside the Coastal Zone Permit Area to the ordinance's effective date, January 12, 2026. Section 18 separately ties coastal operation to final certification or, if the Commission certifies with modifications, 30 days after enactment of those modifications. The repository doesn't assert a coastal operative date. [Read pages 465–466](https://sfbos.archive.sf.gov/sites/default/files/o0245-25.pdf#page=465) and the [Planning Department's account of the law](https://sfplanning.org/project/expanding-housing-choice).

Treat these locators as places to inspect. Extracted headings don't tell you whether the nearby text is added, revised, or struck out. The scanner doesn't reconstruct typography, tables, incorporated regulations, or section lists replaced by reference without a printed body. It doesn't rule out later changes.

## Official routes and remaining gaps

- The [City's municipal-code page](https://www.sfgov.org/node/335) links to the [official American Legal Publishing edition](https://codelibrary.amlegal.com/codes/san_francisco/latest/overview). Direct automated requests returned `403`. The publisher's documented Download control works separately; see [current publisher export](CURRENT-EXPORT.md) for the verified coverage and reproduction steps.
- The publisher lists a [San Francisco Municipal Code USB](https://shop.amlegal.com/san-francisco-municipal-code-on-usb) that uses Folio Views on Windows. It also sells the [Building Inspection Commission codes separately](https://shop.amlegal.com/San-Francisco-Building-Inspection-Commission-Codes_c_31.html). The project hasn't acquired either product or verified export functionality, amendment coverage, or reuse permissions.
- The [San Francisco Public Library's Government Information Center](https://sfpl.org/locations/main-library/government-information-center/san-francisco-government/san-francisco-2) maintains print editions. The [City Attorney's 2016 publication procurement](https://www.sfcityattorney.org/wp-content/uploads/2015/07/RFP-for-Publication-of-San-Francisco-Municipal-Codes.pdf#page=5) describes a historical staff/Clerk download requirement. Neither establishes a public structured export for the audited edition.
- The [official Building Code docket](https://sfgov.legistar.com/LegislationDetail.aspx?GUID=E0F33D64-5D3C-449A-9A63-EEB1E484E417&ID=7667734) lists draft and final attachments as separate documents. Use the final exhibit and match it to the signed enactment; don't substitute the draft. The [California Building Standards Commission's 2025 filing index](https://www.dgs.ca.gov/BSC/Codes/2025-Ordinances) describes how to request filed copies. The project hasn't requested copies or reused the incorporated State/model code text.
- The [City's Open Law initiative](https://innovatesf.com/open-sub/openlaw/) publishes historical material for reuse under its notice. It doesn't supply a current equivalent to the pinned 2014 text export. [San Francisco Planning's interim controls](https://sfplanning.org/interim-controls) and published zoning maps form separate layers, not missing chapter text. [Zoning Maps source inventory](ZONING-MAP.md) checks the City web map linked by the publisher without importing geometry or parcel data.

A full structural update needs an authorized extract with exact edition information, a source inventory, and a way to distinguish official legal text from publisher material. Without that extract, the verified publication data, Board records, and signed PDF locators remain separate.

## Reproduce the signed locator index

The normal check uses Python and the committed metadata:

```sh
python3 tools/recent.py check
python3 tools/recent.py lookup sf_planning 206.10
```

If you need to recreate the index from source, install Poppler and download the selected public Board PDFs to a temporary directory:

```sh
work=$(mktemp -d)
python3 tools/recent.py fetch "$work"
python3 tools/recent.py capture "$work" --output "$work/recent-enactments.json"
cmp data/coverage/recent-enactments.json "$work/recent-enactments.json"
```

The capture stops if a printed file/ordinance pair or known page boundary disagrees. If the bytes or extracted locations change, inspect the original before changing the snapshot. Don't add the PDFs or full extracted text to Git.
