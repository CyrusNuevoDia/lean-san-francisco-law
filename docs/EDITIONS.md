# S-97 edition and cutoff notices

The [city-designated publisher](https://codelibrary.amlegal.com/codes/san_francisco/latest/overview)
does not give every code the same currency date. This independently checked
sidecar covers the **19** catalogue roots plus all **7** Building Inspection
Commission title pages. It is a factual transcription of the dated metadata
visible on December 9, 2026, not a copy of publisher text or a reconstruction
of operative law. No date is inherited from a parent publication when a child
has its own date or no date.

- Transportation Division I cites a Board ordinance; Division II cites a
  separate resolution. Treating both as Board ordinances is a category error.
- The Charter's title-page date is the publisher's ballot-amendment notice.
  The separate Planning zoning maps are an external pointer, not dated text.
- The BIC title pages distinguish books labeled 2025 from later
  amendments. Five give a December 31, 2025 adoption-through date;
  [Building](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_building/0-0-0-91586)
  cites Ordinance 137-26; the [Housing title page](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_building/0-0-0-52855)
  cites 234-26 effective December 5, 2026. The latter is consistent with that
  ordinance and shows why the incorrect older Housing line on the publisher's
  general overview is not evidence that the code body is stale.

Run:

    python3 tools/editions.py
    python3 tools/editions.py --details
    python3 tests/test_editions.py

The check requires one row per expected source scope and uses the independent
Board archive and recent registers to match ordinance notices. Fifteen
observations specify matching **number and file**; three only print a number.
All 18 notice dates agree with the corresponding record's single effective
date. Several separate scope observations legitimately point to the same Board
action. Number-only joins are explicitly weaker than verifying a printed pair.
The checker does not convert a compound history date into a guessed single
effective date, or equate approval, effective, and operative dates. These
are executable metadata checks, distinct from Lean rule proofs.
