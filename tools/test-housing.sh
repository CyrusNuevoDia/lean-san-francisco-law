#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/.."
cli=$PWD/.lake/build/bin/sf-law
casefn() {
    "$cli" case housing "$1" existing-sleep-only "$2" "$3" "$4" 2 1 "$5" covered-occupancy-refusal "$6" | head -n 1
}
test "$(casefn 20261204 84 not-lawful 70 family other-area-ok)" = 'Ceiling: fails; sleeping area: meets; occupancy-only refusal: modeled prohibition triggered.'
test "$(casefn 20261205 84 not-lawful 70 family other-area-ok)" = 'Ceiling: meets; sleeping area: meets; occupancy-only refusal: modeled prohibition triggered.'
test "$(casefn 20261205 83.999 not-lawful 70 family other-area-ok)" = 'Ceiling: fails; sleeping area: meets; occupancy-only refusal: modeled prohibition triggered.'
test "$(casefn 20261205 83.999 lawful 70 family other-area-ok)" = 'Ceiling: lawful-construction exception; sleeping area: meets; occupancy-only refusal: modeled prohibition triggered.'
test "$(casefn 20261205 83.999 unknown 70 family other-area-ok)" = 'Ceiling: unresolved; sleeping area: meets; occupancy-only refusal: modeled prohibition triggered.'
test "$(casefn 20261205 84 not-lawful 70 not-family other-area-ok)" = 'Ceiling: meets; sleeping area: fails; occupancy-only refusal: trigger not shown (not permission).'
test "$(casefn 20261205 84 not-lawful 70 unknown other-area-ok)" = 'Ceiling: meets; sleeping area: unresolved; occupancy-only refusal: unresolved.'
test "$(casefn 20261205 84 not-lawful 120 unknown other-area-ok)" = 'Ceiling: meets; sleeping area: meets; occupancy-only refusal: modeled prohibition triggered.'
test "$(casefn 20261205 84 not-lawful 69.999 unknown other-area-ok)" = 'Ceiling: meets; sleeping area: fails; occupancy-only refusal: trigger not shown (not permission).'
test "$(casefn 20261205 84 not-lawful 70 family unknown)" = 'Ceiling: meets; sleeping area: meets; occupancy-only refusal: unresolved.'
test "$(casefn 20261210 84 not-lawful 70 family other-area-ok)" = 'Ceiling: unresolved; sleeping area: unresolved; occupancy-only refusal: unresolved.'
test "$("$cli" case housing 20261205 outside 84 not-lawful 70 2 1 family covered-occupancy-refusal other-area-ok | head -n 1)" = 'Ceiling: outside scope; sleeping area: outside scope; occupancy-only refusal: outside scope.'
if "$cli" case housing 20261205 existing-sleep-only 83.9999 not-lawful 70 2 1 family covered-occupancy-refusal other-area-ok >/dev/null 2>&1; then exit 1; else test "$?" -eq 64; fi
"$cli" witness housing | grep -F 'December 5 with stale ceiling text: fails.' >/dev/null
printf '%s\n' 'PASS: 14 Housing rule command cases (bounds, exceptions, known/unknown facts and stale witness).'
