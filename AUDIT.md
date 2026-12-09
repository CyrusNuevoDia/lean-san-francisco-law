# San Francisco code audit

Edition **2026 S-97**, observed **2026-12-09**. This is a finding log about the sources we checked, not a ruling about the law. A confirmed source disagreement, a possible citation issue, and a parser gap are different findings. None of the rows below claim a contradiction in the law. See the [proof contract and adversarial checks](docs/SEMANTIC-AUDIT.md).

## Confirmed source disagreements

| Finding | What disagrees | What to cite |
| --- | --- | --- |
| Housing ordinance attribution | [Publisher overview](https://codelibrary.amlegal.com/codes/san_francisco/latest/overview) pairs Ordinance `235-25` with Board file `250975`. [Ordinance 235-25](https://sfbos.archive.sf.gov/sites/default/files/o0235-25.pdf) actually belongs to file `251080`. | The [signed Housing ordinance](https://sfbos.archive.sf.gov/sites/default/files/o0232-25.pdf), [Board register](https://sfbos.archive.sf.gov/ordinances-2025), and [publisher's Building Inspection amendment table](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_building/0-0-0-55048) agree on `232-25 / 250975`. |
| Family Zoning operative date | For `245-25 / 250701`, the [Comprehensive Ordinance List](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_ordtable/0-0-0-289) gives `2026-01-01` as the noncoastal operative date. The [Planning Code reference table](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_planning/0-0-0-70774) gives `2026-01-12` for that same scope. | [Signed §§17–18](https://sfbos.archive.sf.gov/sites/default/files/o0245-25.pdf#page=465) support `2026-01-12` **outside the Coastal Zone Permit Area**. The signed condition for the Coastal Zone is separate; this audit does not resolve its date. |

## Dates and editions that are not disagreements

- **Housing effective and operative dates.** The Board register lists `2025-12-22` as the effective date of `232-25`. Its [signed triennial clause](https://sfbos.archive.sf.gov/sites/default/files/o0232-25.pdf#page=18) gives `2026-01-01` as the operative date. Neither replaces the other.
- **Housing §503.** The [Housing-specific title page](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_building/0-0-0-52855) points to Ordinance `234-26`, effective `2026-12-05`. Its [signed amendment](https://media.api.sf.gov/documents/o0234-26.pdf#page=2) expressly revises §503. The [current captured section](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_building/0-0-0-53885) includes the revised dimensions. This is a scope/date check, not a discrepancy; the general overview cutoff belongs to a different scope. Use the signed amendment and dated section before relying on an older excerpt.

## Possible citation issues (14)

These headings and numeric anchors disagree in the pinned publisher downloads. They remain separate candidates until the signed enactment or another independently verified record resolves them. A live page may change. In the Police example, the [article index](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_police/0-0-0-4326) also says `1074.17`; that corroborates the anchor, not the law. Deleted-as-marked rows are not counted as operative law.

| Collection | Printed heading | Numeric anchor candidate | Publisher marker |
| --- | --- | --- | --- |
| sf_admin | [`4.20-1`](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_admin/0-0-0-1683) | `420-1` | unmarked |
| sf_admin | [`5-15-1`](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_admin/0-0-0-73974) | `5.15-1` | unmarked |
| sf_admin | [`19.23`](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_admin/0-0-0-47597) | `19A.23` | unmarked |
| sf_admin | [`96C.4`](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_admin/0-0-0-61375) | `96C.5` | unmarked |
| sf_building | [`5.101`](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_building/0-0-0-87693) | `G5.106` | unmarked |
| sf_building | [`5.103`](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_building/0-0-0-87697) | `G5.106` | unmarked |
| sf_building | [`5.104`](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_building/0-0-0-87721) | `G5.106` | unmarked |
| sf_building | [`5.105`](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_building/0-0-0-87727) | `G5.106` | unmarked |
| sf_building | [`5.201`](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_building/0-0-0-87768) | `G5.106` | unmarked |
| sf_health | [`1009.6`](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_health/0-0-0-3009) | `1009.71` | unmarked |
| sf_health | [`1009.55`](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_health/0-0-0-3167) | `1009.35` | unmarked |
| sf_health | [`1009.71`](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_health/0-0-0-57639) | `1009.70` | deleted as marked |
| sf_police | [`1070.7`](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_police/0-0-0-3695) | `1070.7.1` | unmarked |
| sf_police | [`1047.17`](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_police/0-0-0-4427) | `1074.17` | unmarked |

**Not counted as errors:** 325 Building Inspection namespace aliases. [Housing §503](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_building/0-0-0-53885) and its publisher alias `H503` identify the same captured destination under the Housing subcode.

## Body coverage and open work

| Scope | Headers | Unmarked with body | Unmarked without recognized body | Marked non-body |
| --- | ---: | ---: | ---: | ---: |
| 16 whole collections | 10,720 | 9,614 | 140 | 966 |
| [Planning Article 1.7 only](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_planning/0-0-0-44218) | 41 | 34 | 2 | 5 |

“Without recognized body” means the compiler recognized no substantive body blocks. It does **not** mean the provision has no text or was repealed. For follow-up, open the original export, check whether the display uses a different markup shape, and compare any replacement to a signed enactment. The marked group is accounted for separately. The bounded Planning capture is not the full Planning Code. The Comprehensive Ordinance List is an auxiliary table, and [Zoning Maps](docs/ZONING-MAP.md) is a separate spatial inventory. Neither is a missing collection of parsed prose.

## Reproduce

- `python3 tools/audit_findings.py json` emits source-linked findings, positions and SHA-256 pins, all 325 aliases, and counts for each collection. `python3 tools/audit_findings.py check` checks this page against those inputs.
- `lake exe sf-law audit` checks the modeled identity case in Lean. The broader log contains both human source observations and automated parser comparisons. Lean does not adjudicate those observations.
- To check the actual bodies privately, follow [Compile the law](docs/COMPILE-LAW.md). After compiling the full and bounded inputs, pass the generated manifest to `python3 tools/audit_findings.py refresh-body path/to/manifest.json`. That command projects only counts and hashes. Re-run `generate` and review the diff; don't add the raw files or Lean body shards to Git.
