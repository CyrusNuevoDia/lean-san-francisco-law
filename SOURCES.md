# Sources and audit boundary

Capture date: **2026-12-09 UTC**. This is a frozen local research snapshot.

## Designated publisher and coverage

The City directs readers to the [Municipal Codes](https://www.sfgov.org/node/335), hosted by [American Legal Publishing](https://codelibrary.amlegal.com/codes/san_francisco/latest/overview). The [Public Library's Government Information Center](https://sfpl.org/locations/main-library/government-information-center/san-francisco-government/san-francisco-2) maintains the print editions. The codifier's online text carries a currency disclaimer. This project does not replace signed ordinances or official print copies.

The overview displayed **2026 S-97**. The general update line named Ordinance `227-26`, file `261014`, effective 2026-11-30; its Building Inspection Commission note reported `234-26`, effective 2026-12-05. These publisher links are mutable. The Charter, Planning, Transportation, and other code-specific currency statements cannot be inferred from the general cutoff.

`code-index.json` covers **the complete overview navigation**, not provisions reached by expanding every document. It retains 19 roots and 638 descendants at the overview's rendered depth, including headings, maps, index/preface entries, reserved regions, and building-code editions. A navigation entry is not necessarily operative law. Alternate-link text for the same target is counted once; two distinct targets with the same label would need explicit disambiguators. All normalized IDs here were distinct. Navigation codes, printed structural numbers, markers and ordering are retained; publisher editorial descriptions, menus and footer links are not.

| Position | Recorded identifier | Primary verification |
| ---: | --- | --- |
| 1 | `sf_charter:volume:root` | [Charter landing page](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_charter/0-0-0-52610) |
| 13 | `sf_charter:article:VIIIA` | [Charter Article VIIIA](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_charter/0-0-0-582) |
| 249 | `sf_business:article:12-A`, marked repealed | [Business and Tax Regulations Code Article 12-A](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_business/0-0-0-1956) |
| 657 | `sf_building:aux:amendment-table` | [BIC Table of Amendments](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_building/0-0-0-55048) |

### Updating the overview

The publisher's direct HTTP request returned access denied during the build; the publicly indexed rendered overview was accessible. No workaround for the restriction was used. The JSON is a normalization of the observed public navigation, not a raw response or promise that direct fetch works. To capture a later edition from the ordinarily accessible public view:

1. Record the overview URL, edition, observation time and dated publication claims from the respective publication notes.
2. From the first Charter collection through the BIC amendment table, take each navigation target once in display order. Keep the collection, printed kind/number, and reserved/repealed markers. Map unnumbered guide entries to identifiers such as `preface` or `amendment-references`. Use separate layers for enacted ordinances and provisions. Keep positions contiguous.
3. Compare first, last and irregular records to source, then use `python3 tools/catalog.py diff old.json new.json` and validation against the entire corpus. Review missing or ambiguous IDs before adopting a capture. Review frozen-count and individual evidence proofs if deliberately updating the snapshot.

The City Open Law historical XML is not treated as current law. The publisher's [Comprehensive Ordinance List](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_ordtable/0-0-0-2) is an amendment index, not the enacted-ordinance register we ingest.

## Board of Supervisors registers

Both Board pages fetched directly over HTTPS as public HTML on Jarvis. Raw response SHA-256 hashes are stored alongside each compact projection. HTML bytes are not vendored; a later request may return different bytes even if the records are unchanged. Each row preserves display position, enactment number, Board file, reported effective date or compound label, its official PDF link, and any additional PDF links. All visible ordinance rows on those two pages were parsed; no bulk PDF download was necessary.

| Source | First and last ID in snapshot | Irregular readback |
| --- | --- | --- |
| [2025 Board archive](https://sfbos.archive.sf.gov/ordinances-2025) | `0001-25` / file `240872` through `0263-25` / file `251114` | `0010-25` / file `250040` has two effective-date labels |
| [2026 SF.gov register](https://www.sf.gov/ordinances-2026) | `0001-26` / file `250385` through `0251-26` / file `261055` | `0225-26` / file `260792` spans several paragraphs; `0039-26` includes a separate related PDF |

The dataset does not assert there were no later enactments in 2026 or that effective dates equal operative dates. Resolutions, motions, agenda items, ordinances outside these pages, full text, and propagation between portals are out of scope. A reported effective-date label that cannot be normalized to one date is kept, not guessed.

## Historical Board archives

The City's [historical landing page](https://sfbos.archive.sf.gov/ordinances) links annual registers for 1999–2026. The historical extension captures **every displayed ordinance row in the annual tables for 1999–2024**: 7,309 rows and 7,308 distinct printed ordinance labels. The two recent indexes add 514 rows, for **7,823 Board rows with provenance in total**. Only the 2025 and 2026 rows are embedded in the generated Lean audit. History is a separate offline Python-checked searchable series, not a claim about dates or codes in force.

The oldest captured row is `0001-99`, file `982047`, in the [1999 archive](https://sfbos.archive.sf.gov/ordinances-1999); the last 2024 row is `0306-24`, file `241117`, in the [2024 archive](https://sfbos.archive.sf.gov/ordinances-2024). The manifest records per-year source URLs, raw response hashes, search coverage and anomalies. Row counts are not raw hyperlink counts: one visible record may have supplementary links, and page furniture is not a legislative row.

Two older rows have a printed year or number that disagrees with their source links:

- The [2009 archive](https://sfbos.archive.sf.gov/ordinances-2009) labels Board file `090706` **0170-10**, but points to [o0170-09.pdf](https://sfbos.archive.sf.gov/ftp/uploadedfiles/bdsupvrs/ordinances09/o0170-09.pdf). Its certification records final passage in July 2009. The 2010 table also lists **0170-10** for a different file. A lookup returns both records rather than picking a winner.
- The [2011 archive](https://sfbos.archive.sf.gov/ordinances-2011) labels Board file `101445` **0013-44**, but points to [o0013-11.pdf](https://sfbos.archive.sf.gov/ftp/uploadedfiles/bdsupvrs/ordinances11/o0013-11.pdf), and the [Board's January 11, 2011 minutes](https://sfbos.org/ftp/meetingarchive/full_board/ftp/uploadedfiles/bdsupvrs/bosagendas/minutes/2011/m011111.pdf#page=2) identify it as **13-11**.

These are visible publication-label discrepancies. Raw printed numbers and exact link targets stay in the dataset, and the checks do not “fix” or reject the source. Five nonstandard printed file labels and 3,563 absent effective-date labels are likewise retained. No count is a statement about how many ordinances the City's full historical legislative records contain or whether they apply today.

### Historical capture replay

The verifier is offline and requires only the committed JSONL and manifest. Raw HTML can be independently reacquired if each City page is available. Capture to a separate directory first:

```sh
mkdir -p /tmp/sf-board-html
curl --fail --location https://sfbos.archive.sf.gov/ordinances -o /tmp/sf-board-html/directory.html
for year in $(seq 1999 2024); do
  curl --fail --location "https://sfbos.archive.sf.gov/ordinances-$year" -o "/tmp/sf-board-html/$year.html" || exit
  sleep 0.2
done
python3 tools/history.py capture /tmp/sf-board-html --observed-at "$(date -u +%F)" --output /tmp/sf-board-replay
python3 tools/history.py check
python3 tools/history.py lookup 0170-10
```

Where the original inputs and observation date are unchanged, replay is byte-identical. Later source-page changes may alter hashes and records. Older document links are retained as published, including any legacy HTTP links; do not infer that every linked PDF is still available.

## Housing overview mismatch

Observed in the publisher's general overview, not in an operative provision:

| Source | Observed file / ordinance |
| --- | --- |
| [Publisher overview](https://codelibrary.amlegal.com/codes/san_francisco/latest/overview), Housing note | `250975` / **235-25** |
| [Signed Housing ordinance](https://sfbos.org/sites/default/files/o0232-25.pdf), [Legistar file 250975](https://sfgov.legistar.com/LegislationDetail.aspx?GUID=BD2F8237-6A9E-4448-ACC1-698684F9840D&ID=7684871), [Board 2025 archive](https://sfbos.archive.sf.gov/ordinances-2025) | `250975` / **232-25** |
| [BIC amendment table](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_building/0-0-0-55048), [Housing § 101](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_building/0-0-0-53526) | `250975` / **232-25** |
| [Other signed ordinance](https://sfbos.org/sites/default/files/o0235-25.pdf), [Board 2025 archive](https://sfbos.archive.sf.gov/ordinances-2025) | `251080` / **235-25** |

The model validates those file/number relationships against the Board data. `reconcile` distinguishes an agreement, a wrong-but-existing number, a number missing from the snapshots, a missing file, and an ambiguous join. Two control pairs (general-code `261014` / `0227-26`, and the BIC amendment table's housing pair) agree with the Board. This is a specific editorial discrepancy, not a conclusion about the law or all codifier metadata.

## Manually reviewed formal models

| Model and primary section | Premises and condition | Outside scope |
| --- | --- | --- |
| [Admin § 67.7(a), (c)](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_admin/0-0-0-19548) | Covered policy body's regular meeting; confirmed timing of current website agenda and accessible physical posting, in whole hours; both at least 72 hours before the meeting. `absent` means confirmed missing, not unknown. | Agenda wording, location beyond the supplied accessibility fact, disability access, testimony, special meetings, emergency action and notice rules elsewhere. |
| [Environment § 1703.5(a), (c), (d)](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_environment/0-0-0-2807) and [City Environment Department](https://www.sfenvironment.org/checkoutbag) | Ordinary covered Store sale from July 2020, per eligible bag, no exception/waiver; minimum 25 U.S. cents. | Receipt content, material eligibility, refunds, food assistance, leftover food, qualifying free promotions, and waiver scope. Excluded contexts are not permissions. Subsection (e) explicitly refers to [§ 1705](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_environment/0-0-0-2826); the typed edge checks that the target is in the selected set. |
| [Park § 5.03](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_park/0-0-0-270) | Domestic cat in an applicable park: at most six feet of leash, or the carrier meets the stated ventilation condition. The input is in whole inches. | Whether the park is covered, animal classification, whether the carrier really provides sufficient air, and other park and health rules. |

Lean checks only claims under supplied or hypothetical facts. It does not certify the text, fix publication errors or determine legal compliance.

### V2 evidence separation

[PROVISIONS.md](docs/PROVISIONS.md) specifies the pinned historical source, the 2026 signed-PDF evidence and temporal certificates. [EDITIONS.md](docs/EDITIONS.md) specifies collection and BIC title-page metadata separately from any consolidated body.

See [sources for current provisions](docs/CURRENT-SOURCES.md) for the selected signed 2025 enactments, the disclosure boundary for incorporated exhibits, and the publisher’s edition and access options.
