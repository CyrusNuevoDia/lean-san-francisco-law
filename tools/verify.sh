#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/.."
python3 tools/catalog.py check
python3 tools/history.py check
python3 tools/editions.py
python3 tools/provisions.py check
python3 tools/signed.py check
python3 tools/recent.py check
python3 tools/coverage_cases.py check
python3 tools/historical_lean.py check
python3 tools/current_export.py check
python3 tools/current_export_lean.py check
python3 tools/zoning_map.py check
python3 tools/audit_findings.py check
python3 -m unittest discover -s tests
lake build
./tools/check-constraint-audit.sh
trust=$(lake env lean tests/ProofTrust.lean)
historical_trust=$(lake env lean tests/HistoricalTrust.lean)
current_trust=$(lake env lean tests/CurrentExportTrust.lean)
printf '%s\n' "$trust" "$historical_trust" "$current_trust"
printf '%s\n' "$trust" "$historical_trust" "$current_trust" | python3 tools/check_proof_trust.py
./tools/test-housing.sh
python3 tools/test_housing_mutants.py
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
test "$(.lake/build/bin/sf-law case digest 300 85 not-required)" = 'Length: meets; transmission: meets.'
test "$(.lake/build/bin/sf-law case digest 301 84 required)" = 'Length: meets; transmission: fails.'
test "$(.lake/build/bin/sf-law case digest 301 85 unknown)" = 'Length: unresolved; transmission: meets.'
if .lake/build/bin/sf-law case digest 301 85 guessed >/dev/null 2>&1; then exit 1; else test "$?" -eq 64; fi
python3 tools/current_export.py lookup sf_elections 515 | grep -F '/sf_elections/0-0-0-202' >/dev/null
python3 tools/current_export.py lookup sf_admin 67.7 | grep -F '/sf_admin/0-0-0-19548' >/dev/null
python3 tools/current_export.py lookup sf_port 5.1 | grep -F '/sf_port/0-0-0-177' >/dev/null
python3 tools/current_export.py lookup sf_park 5.03 | grep -F '/sf_park/0-0-0-270' >/dev/null
python3 tools/current_export.py lookup sf_environment 1703.5 | grep -F '/sf_environment/0-0-0-2807' >/dev/null
python3 tools/current_export.py lookup sf_campaign 1.110 | grep -F '/sf_campaign/0-0-0-111' >/dev/null
python3 tools/current_export.py lookup sf_charter 13.103 | grep -F '/sf_charter/0-0-0-1193' >/dev/null
python3 tools/current_export.py lookup sf_laboremployment 101.1 | grep -F '/sf_laboremployment/0-0-0-6704' >/dev/null
python3 tools/current_export.py lookup sf_subdivision 1356 | grep -F '/sf_subdivision/0-0-0-510' >/dev/null
python3 tools/current_export.py lookup sf_publicworks 250.017 | grep -F '/sf_publicworks/0-0-0-2120' >/dev/null
python3 tools/current_export.py lookup sf_police 2313 | grep -F '/sf_police/0-0-0-5873' >/dev/null
python3 tools/current_export.py lookup sf_police 1074.17 | grep -F 'export anchor also labels 1074.17; not reconciled' >/dev/null
python3 tools/current_export.py lookup sf_building B101A | grep -F 'publisher subcode alias B101A' >/dev/null
python3 tools/current_export.py lookup sf_fire 101 | grep -F '/sf_fire/0-0-0-47809' >/dev/null
python3 tools/current_export.py lookup sf_transportation 1124 | grep -F '/sf_transportation/0-0-0-54540' >/dev/null
if python3 tools/current_export.py lookup sf_elections 999999; then exit 1; else test "$?" -eq 2; fi
python3 tools/recent.py lookup sf_planning 206.10 | grep -F '#page=11' >/dev/null
python3 tools/recent.py lookup sf_business 8 | grep -F '#page=463' >/dev/null
if python3 tools/recent.py lookup sf_building 101A; then exit 1; else test "$?" -eq 2; fi
python3 tools/provisions.py lookup sf_transportation 1124 | grep -F 'Transportation.txt#L2719' >/dev/null
if python3 tools/provisions.py lookup sf_environment 999999; then exit 1; else test "$?" -eq 2; fi
.lake/build/bin/sf-law coverage | grep -F '2026-12-05: ["0092-26", "0234-26"]' >/dev/null
printf '%s\n' 'PASS: generation, parser mutations, Lean proofs, and executable smoke tests.'
