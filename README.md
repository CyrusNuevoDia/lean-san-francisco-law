# Lean San Francisco Law

A reproducible audit of San Francisco's published municipal-law sources and 1999–2026 ordinance register, with source-linked Lean 4 models.

**One real discrepancy:** the publisher's overview labels Housing Code file **250975** as Ordinance **235-25**. The Board register, signed ordinance, § 101 history, and the publisher's own amendment table say **232-25**. The number **235-25** actually belongs to Board file **251080**. The audit checks the file-to-ordinance relationship, so this is detected as a wrong-but-existing number, not a missing one. It is an editorial index mismatch, not a finding that any law is invalid. [Evidence and limitations](SOURCES.md#housing-overview-mismatch).

## Coverage audit v2

The catalogue is no longer the end of the audit. There are three separate layers:

| Layer | Verified capture | Boundary |
| --- | --- | --- |
| Current codifier editions | 19 root collections and 7 BIC subcodes; 30 scoped title-page observations | Index and edition notices, not every 2026 provision |
| City-published historical provisions | All 18 Open Law TXT exports; 13,645 typed heading candidates across 21 groups; 22,144 classified reference candidates, including 3,439 one-target results with kernel-checked target witnesses | Pinned 2014 export; not current law |
| Current signed evidence | All 251 linked 2026 Board PDFs; independent first-page identity readback and 291 narrow body amendment candidates | Legislative evidence, not a reconstruction of the consolidated code |

Of the historical reference candidates, 3,439 have a unique in-snapshot
heading match, including base-section-only matches. The independent
TOC/body check matches 8,695 of 8,699 distinct file/ID candidates and leaves
the other four at their original TOC line for review.

Start with [Coverage and effective-date demonstrations](docs/PROVISIONS.md)
and [Current edition audit](docs/EDITIONS.md). For a small executable demo:

    python3 tools/provisions.py lookup sf_transportation 1124
    python3 tools/provisions.py where-used sf_charter 16.108
    python3 tools/signed.py check
    lake exe sf-law coverage

## What's in the snapshot

| Layer | Captured scope | Coverage |
| --- | --- | ---: |
| Published code navigation | Every distinct entry in the designated publisher's **2026 S-97 overview tree**, as observed on 2026-12-09 UTC | **19** top-level collections, **657** rows including roots and auxiliary rows |
| Enacted ordinance rows in Lean | All visible rows on the Board's [2025 archive](https://sfbos.archive.sf.gov/ordinances-2025) and [2026 register](https://www.sf.gov/ordinances-2026) at capture | **263** in 2025 + **251** in 2026 |
| Older Board archives | All 26 annual public indexes, **1999–2024**, extracted and checked separately | **7,309** older rows; **7,823** Board rows in all |
| Pinpoint references | Manually reviewed provision locators inside the catalogue | **5** provision records, **1** explicit provision-to-provision edge |
| Formal rule cases | Isolated regular-meeting posting, ordinary checkout-bag charge, and domestic-cat restraint conditions | **3** rule models, with boundary and out-of-scope examples |
| Cross-source reconciliation | Individually selected publisher file/number claims joined against the Board data | **3** pairs: **2** match, **1** wrong-but-existing ordinance number |

The navigation is not a section-level text corpus. It contains factual identifiers, ordering and printed markers such as reserved or repealed, not the codifier's chapter-heading prose or commentary. It includes the Charter, published code collections, Zoning Maps and ordinance-list roots, and the Building Inspection Commission volume with its seven code editions. We do not infer current law from a row or its absence. See [SOURCES.md](SOURCES.md).

## Try it locally

Install [Lean via elan](https://lean-lang.org/install/) and have Python 3.10+ available. The project pins Lean **4.33.1**, depends only on Lean/Std and Python's standard library, and makes no network requests during verification once the toolchain is available.

```sh
./tools/verify.sh
lake exe sf-law audit
lake exe sf-law lookup 250975
lake exe sf-law lookup sf_environment:1703.5
lake exe sf-law lookup sf_environment:999999   # not indexed; exit 2
lake exe sf-law examples
python3 tools/history.py lookup 0170-10      # two historical rows share this printed label
lake exe sf-law case agenda 80 71              # fails: website under 72h
lake exe sf-law case bag 25                    # meets the in-scope price threshold
lake exe sf-law case cat 73 no-box             # fails: leash exceeds 72 inches
```

`audit` exits 0 when structural checks pass and separately surfaces the known metadata discrepancy. `audit --strict` exits 3 when any selected publisher pair disagrees. A missing key says **not indexed**, not “does not exist in law.” Passing a hypothetical case means the supplied facts meet an isolated predicate, not an approval or legal determination.

### Regenerate and compare snapshots

```sh
python3 tools/catalog.py check
python3 tools/catalog.py generate  # from checked-in metadata, offline and deterministic

# Optional public Board page refresh; no account or publisher session needed.
curl --fail --location https://www.sf.gov/ordinances-2026 -o /tmp/sf-ordinances-2026.html
python3 tools/catalog.py capture-ordinances 2026 /tmp/sf-ordinances-2026.html \
  --observed-at "$(date -u +%F)" --output /tmp/sf-ordinances-2026-now.json
python3 tools/catalog.py diff data/snapshots/ordinances-2026.json /tmp/sf-ordinances-2026-now.json
```

The historical lookup reports original records, not corrected guesses. For the 26 older pages and reproducible replay, see [Historical Board archives](SOURCES.md#historical-board-archives).

The 2025 adapter takes the [Board archive HTML](https://sfbos.archive.sf.gov/ordinances-2025). Both paths read visible records, not embedded state. They retain compound effective date labels and related PDF links. Capture into a temporary file first; the diff shows changes by enactment ID and ignores snapshot ordering and capture time. The publisher overview is a checked-in normalized observation, not a live scraper; [update instructions](SOURCES.md#updating-the-overview).

## How the evidence fits

- `data/archive/` is the separate, hash-checked historical series (not embedded in Lean). `data/snapshots/` is the Lean audit baseline. `data/sections.json` adds pinpoint source records, an explicit edge and hand-audited publication claims.
- `tools/catalog.py` validates scopes, IDs, dates, references and joins before generating `SanFranciscoLaw/Generated.lean`. Tests inject duplicate data and unresolved references.
- `SanFranciscoLaw/Proofs.lean` checks facts in Lean's kernel and proves the rule thresholds for all natural inputs in the modeled domains. `tests/ProofTrust.lean` prints the proofs' dependencies.
- [GOAL.md](GOAL.md) is the cold verifier. [SOURCES.md](SOURCES.md) specifies source scope, proof assumptions and primary links. [NOTICE.md](NOTICE.md) separates provenance and rights.

Method inspiration: [Lean Montréal Law](https://github.com/hristovassilev/lean-montreal-law) separates a catalogue audit from selected source articles; [Lean Canadian Law](https://github.com/richardsondx/lean-canadian-law) uses generated structural data and kernel-checked reference claims. This repo is independent and does not reuse their code or data. Unlike the federal XML project, this snapshot is not a full section corpus.

**Not legal advice.** Source rows can be incomplete or superseded. Lean does not check whether we read or modeled the law correctly. Consult the actual provision, legislative record and applicable exceptions.
