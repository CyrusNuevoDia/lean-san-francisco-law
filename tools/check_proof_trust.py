#!/usr/bin/env python3
"""Accept only Lean's standard proof principles; all project proofs must be inspected."""
import re
from pathlib import Path
import sys

allowed = {"propext", "Classical.choice", "Quot.sound"}
root = Path(__file__).resolve().parents[1] / "SanFranciscoLaw"
files = [root / f for f in ("Proofs.lean", "CoverageProofs.lean", "HistoricalModel.lean", "HistoricalIndex.lean",
    "CurrentExportModel.lean", "CurrentExportFacts.lean", "DigestRule.lean", "HousingRule.lean")]
files += sorted((root / "Historical").glob("Block*.lean"))
source = "\n".join(path.read_text() for path in files)
expected = set(re.findall(r"^theorem (\w+)", source, flags=re.M))
reports = {}
# Lean indents wrapped axiom lists. Treat a wrap as whitespace while keeping
# a full report per named theorem, and reject diagnostics or unrelated output.
output = re.sub(r"\n +", " ", sys.stdin.read())
for line in output.splitlines():
    m = re.fullmatch(
        r"'SanFranciscoLaw\.(\w+)' (?:does not depend on any axioms|depends on axioms: \[([^\]]+)\])",
        line.strip(),
    )
    if not m or m[1] in reports:
        sys.exit(f"Unrecognized or repeated proof-trust report: {line.strip()}")
    reports[m[1]] = set() if not m[2] else {a.strip() for a in m[2].split(",")}
extra = {name: deps - allowed for name, deps in reports.items() if deps - allowed}
if set(reports) != expected or extra:
    sys.exit(f"Proof trust check failed: missing={expected - reports.keys()}, "
             f"unexpected={reports.keys() - expected}, disallowed={extra}")
print(f"PASS: {len(reports)} named theorems; no axioms beyond Lean's standard proof principles.")
