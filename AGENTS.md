# Working on Lean San Francisco Law

Keep the repository a reproducible, source-linked audit. Do not treat a data row, a successful build, or a proved proposition as a determination about the law in force. Resolve uncertainty by finding the relevant primary record or labeling the gap.

## Entry points

- Start with `README.md`, `SOURCES.md`, `NOTICE.md`, and `GOAL.md`. Read `docs/PROVISIONS.md`, `docs/EDITIONS.md`, or `docs/CURRENT-SOURCES.md` for the layer you change.
- Use the pinned `lean-toolchain`, Python 3.10 or later, and the Python standard library. Standard verification must not require network access, Poppler, or Tesseract. Raw PDF replay uses Poppler and, for some 2026 first-page headers, Tesseract with English data.
- Run `./tools/verify.sh` from the root. Before delivery, run it from a clean export of the actual commit. `lake exe sf-law audit --strict` deliberately exits 3 for a known source disagreement; a missing lookup exits 2 rather than asserting an item does not exist.
- Keep work scoped to this repository. Do not add a remote or publish unless the owner authorizes the destination and scope.

## Source layers

1. `data/snapshots/`: publisher navigation and recent Board registers. `tools/catalog.py` validates facts and writes `SanFranciscoLaw/Generated.lean`. Regenerate with `python3 tools/catalog.py generate`; do not edit the generated file.
2. `data/archive/`: annual Board-register records before 2025. Use `tools/history.py` and preserve printed identifiers, source positions, and independently reported dates. Do not force duplicate historical enactment labels into a fabricated unique mapping.
3. `data/historical-provisions/`: from every text file in the pinned City Open Law release. `tools/provisions.py` verifies input hashes and keeps ambiguous, outside-source, and no-match results distinct. Preserve the required Open Law notice. Use `python3 tools/historical_lean.py generate` to generate the typed headings and witness checks.
4. `data/edition-notices.json`: current-edition title-page observations. `tools/editions.py` reconciles printed claims without inventing a Board file number when it isn't printed. Don't infer amendment coverage or text status from an edition title.
5. `data/coverage/signed-2026.json`: Board PDF identity and narrow body-clause candidates. `tools/signed.py` preserves extraction method, digest, and disagreements. Log a visual correction only against exact PDF bytes and a manually read page.
6. `data/coverage/recent-enactments.json`: selected signed 2025 enactments with operative 2026 clauses and printed-heading locators. `tools/recent.py` treats incorporation by reference, local headings, Planning and Business code scopes, and conditional coastal operation differently. Keep the regional/date scope attached to each finding.
7. `data/coverage/zoning-map.json`: follow the codifier's Zoning Maps pointer through the public City experience and web map, then verify the required layers. See `docs/ZONING-MAP.md`. Never treat layer counts as codified provisions or store raw geometry, display assets, or parcel information.
8. `data/coverage/current-export.json`: section destinations from official publisher downloads. The snapshot lists the captured and omitted collections explicitly. Don't count the separate Zoning Maps inventory as a text export. Follow `docs/CURRENT-EXPORT.md` and use `prompts/capture-sf-publisher-exports.md` for browser capture. Adopt explicit local files with `tools/capture_exports.py`; raw bytes and per-file receipts stay in the Git-ignored `.source-captures/` directory. Never force-add them. Never attribute a merged export by CSS order alone or resolve duplicate anchor names across code groups without a verified collection boundary. Re-run `python3 tools/current_export_lean.py generate` after changing the projection. Preserve the out-of-repo raw hashes and report omitted roots, not just successful ones.

9. `SanFranciscoLaw/LawBody.lean` and `tools/compile_law.py`: compile the exact local captures to typed section bodies under ignored `.source-captures/compiled-law-v1/`. Use `python3 tools/compile_law.py check --include-planning-article-1-7` to verify whole and bounded sources separately. Confirm every local shard type-checks; keep text, tables, and compiled artifacts out of Git and public logs. Preserve notes, history, tombstones, unknown shapes, and source scope rather than counting them as operative paragraphs. Follow [body compilation](docs/COMPILE-LAW.md).
10. `SanFranciscoLaw/DigestRule.lean`: source-linked semantic model of two provisions. Keep the rule's factual premises and separate scope explicit; test positive, negative, boundary, exception, and unknown cases without deriving legal authority from the compiler.

11. [AUDIT.md](AUDIT.md) is the generated public finding log. Keep a source disagreement separate from an identifier candidate, a recognized alias, and a coverage gap. Reproduce with `python3 tools/audit_findings.py check`. Update the factual inputs (including evidence URLs and scopes), regenerate the report, and re-check the signed source before changing a finding. Keep any case-specific legal conclusion out of the audit.

## Change and verify

- Pick the correct jurisdiction, source version, and denominator before capture. Keep source URLs, raw-byte digests when available, and exact source locators. Capture to a temporary file outside the checkout and compare it to the frozen snapshot. Explain removals, parser misses, changes in source navigation, and date differences.
- Preserve ordinary, effective, operative, and observed dates as distinct fields. Keep duplicates when the original source repeats a number. Separate exact subsection hits from base-section or printed-heading candidates. Never apply a signed amendment to an incompatible base or assume a deleted line remains operative.
- Use independent records or hand-read page fixtures to check important joins and dates. Include negative tests for the wrong source, malformed keys, wrong scope or date, and ambiguous matches. Test the boundary day before and on any modeled transition.
- Prefer kernel-checkable proofs. Do not use `sorry`, `admit`, `native_decide`, a custom axiom, or an external check as a stand-in for a proof. For a new theorem, add its axiom readback and wire it into `tools/check_proof_trust.py`. Python parse checks, mathematical proofs, and legal interpretation address different questions.
- Store only factual identifiers, dates, positions, links, observations, and independent descriptions or models. Leave downloaded PDFs/HTML/XML, OCR text, publisher editorial material, State/model code text, browser sessions, credentials, and build output out of Git. A public download does not establish reuse rights. Review all committed paths and history before distributing the repo; preserve applicable source notices.
- Use ordinary official access routes. Don't bypass access controls, infer authorization from a public index, buy access, or email a source holder without authorization. If a final exhibit or consolidated edition is unavailable, document the path you tried and leave the boundary visible in both data and docs.

## Semantic audit release bar

Follow [the proof contract](docs/SEMANTIC-AUDIT.md). Record the source and
the translation separately. For a claim of incompatible modeled rules,
require a common applicable case, a kernel-checked no-solution claim, and
tests that reject a nearby wrong result. A plausible reading, a present
citation, or an evidence string cannot stand in for any of these. Keep
counterexamples, legal uncertainty, structural defects, and coverage gaps
in separate categories.
