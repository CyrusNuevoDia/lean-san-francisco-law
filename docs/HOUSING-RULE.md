# Housing §503: a testable change in the answer

An 84-inch ceiling gets different answers on December 4 and December 5, 2026, for **the same modeled sleeping room**. An old-text lookup would still reject it on December 5. That is a counterexample to using the old clause after its replacement, not a contradiction between two laws in force at once.

```sh
lake exe sf-law witness housing
lake exe sf-law case housing 20261205 existing-sleep-only 84 not-lawful 70 2 1 family covered-occupancy-refusal other-area-ok
```

## What the model reasons over

- **Ceiling, §503(a).** The photographic redline in [signed Ordinance 234-26, Board file 260623, page 2](https://media.api.sf.gov/documents/o0234-26.pdf#page=2) changes the ordinary habitable-room minimum from 90 to 84 inches within this existing-building scope. Compare the [City’s older Housing Code PDF](https://media.api.sf.gov/documents/2025_SF_Housing_Code_iNHIu1A.pdf#page=24) with the [amended provision](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_building/0-0-0-53885). The redline retains the exception for a room legally constructed with the relevant condition. The model selects the replacement on the [Board’s December 5 effective date](https://www.sf.gov/ordinances-2026) using the pinned edition evidence; December 4–9 is the only modeled window. The model does not look up permits or adjudicate what was constructed lawfully.
- **Sleeping area, §503(b).** The [published section](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_building/0-0-0-53885) uses 70 square feet and adds 50 square feet for each counted sleeper beyond two in this class. For an established family with minor children, children **under** six are omitted; age six is counted. When family status is unknown, Lean checks the least and most restrictive possible counts. It proves a decisive pass or fail is unchanged by either completion of the missing fact.
- **Occupancy-only refusal, §503(d).** This selected trigger consumes the area result, not the ceiling result. The caller must establish that a covered actor denied or refused the unit based only on actual or potential occupancy of a covered family, and that the other relevant area conditions are satisfied. The model neither guesses who qualifies under §401 nor treats this limited trigger as all of rental law. A trigger not shown is not permission to refuse.

The example supplies 70 square feet, two occupants age six or above, one younger child, the family-status evidence, and the remaining area and refusal facts as stipulations. Then the model:

| Same stipulations, varied fact | Ceiling | Sleeping area | Occupancy-only refusal |
| --- | --- | --- | --- |
| Dec 4, 84 inches, family | Fails | Meets | Modeled trigger |
| Dec 5, 84 inches, family | Meets | Meets | Modeled trigger |
| Dec 5, 83.999 inches, lawful-construction fact established | Exception applies | Meets | Modeled trigger |
| Dec 5, 84 inches, facts rule out the family-with-minors exclusion | Meets | Fails | Trigger not shown |
| Dec 5, 84 inches, family-with-minors status unknown | Meets | Unresolved | Unresolved |

The refusal premise independently assumes a covered §401 family; a family can lack minor children. The last two rows vary eligibility for the separate **minor-child counting** rule, not the covered-refusal premise.

The domain excludes mixed cooking/living/sleeping uses, guest rooms with cooking, other building types, width, and other provisions. The inputs are measured inches and superficial square feet, accepted with up to three decimal places, and counts or evidence you supply. Numbers are not rounded; 83.999 is below 84. A missing measurement, a missing area premise, or a date outside the frozen window is not silently deemed compliant. `outside` and `unknown` room classes have separate outputs.

## What Lean proves, and what humans interpret

[The model](../SanFranciscoLaw/HousingRule.lean) has named kernel-checked proofs for the exact inclusive threshold, the dated switch, a genuine separating witness, the lower/upper bound calculation when family facts are unknown, and independence of the refusal trigger from ceiling facts. This is executable semantics for these selected clauses. The proof does not establish that the translation is the only possible legal interpretation, that all inputs are true, or that a real unit is lawful. The text and dates are separately reviewable evidence. The model does not automatically interpret any string containing the law.

Rebuild and check the command cases with `lake build sf-law && ./tools/test-housing.sh`. The main proof-trust checker reads the axioms of the named theorems.

For a deliberate regression check, run `python3 tools/test_housing_mutants.py` after building. It checks that the named proofs reject keeping the stale height, switching a day late, counting the excluded child, and letting the ceiling result override the occupancy-only trigger.
