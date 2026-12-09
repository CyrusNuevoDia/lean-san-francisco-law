#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/.."
python3 tools/catalog.py check
python3 tools/history.py check
python3 -m unittest discover -s tests
lake build
trust=$(lake env lean tests/ProofTrust.lean)
printf '%s\n' "$trust"
printf '%s\n' "$trust" | python3 tools/check_proof_trust.py
audit=$(.lake/build/bin/sf-law audit)
printf '%s\n' "$audit"
printf '%s\n' "$audit" | grep -F 'Structural keys and selected citation targets: PASS.' >/dev/null
printf '%s\n' "$audit" | grep -F 'publisher number belongs to file 251080' >/dev/null
.lake/build/bin/sf-law lookup sf_environment:1703.5 | grep -F '0-0-0-2807' >/dev/null
.lake/build/bin/sf-law lookup 250975 | grep -F '0232-25' >/dev/null
if .lake/build/bin/sf-law lookup sf_environment:999999; then exit 1; else test "$?" -eq 2; fi
if .lake/build/bin/sf-law audit --strict >/dev/null; then exit 1; else test "$?" -eq 3; fi
test "$(.lake/build/bin/sf-law case agenda 72 72)" = 'meets modeled condition'
test "$(.lake/build/bin/sf-law case agenda 80 71)" = 'fails modeled condition'
test "$(.lake/build/bin/sf-law case bag 25)" = 'meets modeled condition'
test "$(.lake/build/bin/sf-law case bag 24)" = 'fails modeled condition'
test "$(.lake/build/bin/sf-law case cat 72 no-box)" = 'meets modeled condition'
test "$(.lake/build/bin/sf-law case cat 73 no-box)" = 'fails modeled condition'
test "$(.lake/build/bin/sf-law case cat absent box)" = 'meets modeled condition'
printf '%s\n' 'PASS: generation, parser mutations, Lean proofs, and executable smoke tests.'
