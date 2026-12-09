import SanFranciscoLaw.CoverageGenerated

namespace SanFranciscoLaw

inductive HousingDomain
  | existingSleepingOnly | outsideScope | unknown
  deriving Repr, DecidableEq

inductive CeilingEdition
  | immediatelyBefore234 | asAmendedBy234
  deriving Repr, DecidableEq

inductive HousingDimension
  | meets | fails | exceptionApplies | unresolved | outsideScope
  deriving Repr, DecidableEq

inductive OccupancyGround
  | modeledTrigger | triggerNotShown | unresolved | outsideScope
  deriving Repr, DecidableEq

/-- Count age six in the first field. Only younger children enter `underSix`. -/
structure SleepingOccupants where
  sixOrOlder : Nat
  underSix : Nat
  deriving Repr, DecidableEq

/-- The caller establishes these facts. Unknown evidence is not false evidence.
    The refusal evidence includes a covered actor, §401 family, and a refusal or
    denial on the stated basis of the actual/potential number of occupants alone. -/
structure HousingFacts where
  day : Nat
  domain : HousingDomain
  ceilingMilliInches : Option Nat
  legallyConstructedAsSuch : Option Bool
  areaMilliSquareFeet : Option Nat
  sleepingOccupants : Option SleepingOccupants
  familyWithMinorChildren : Option Bool
  coveredOccupancyOnlyRefusal : Option Bool
  otherRelevantAreaConditionsEstablished : Option Bool
  deriving Repr, DecidableEq

structure HousingResult where
  edition : Option CeilingEdition
  ceiling : HousingDimension
  sleepingArea : HousingDimension
  occupancyGround : OccupancyGround
  deriving Repr, DecidableEq

/-- Locate the exact signed amendment independently reconciled against the Board register. -/
def housingCeilingEvidence : Option SignedSectionAmendment :=
  housingLaterSignedRecords.find? (fun r =>
    r.number == "0234-26" && r.boardFile == "260623" && r.sectionId == "503" && r.pdfPage == 2)

/-- Restrict the model to the before/on boundary and the frozen S-97 observation.
    Day is a calendar date encoded YYYYMMDD; this short range is wholly in one month. -/
def housingCeilingEdition (day : Nat) : Option CeilingEdition := do
  let revision ← housingCeilingEvidence
  if day < 20261204 || observationDay < day then none
  else if day < revision.effective then some .immediatelyBefore234
  else some .asAmendedBy234

/-- For habitable sleeping-only rooms in existing buildings, in thousandths of an inch. -/
def housingCeilingMinimum : CeilingEdition → Nat
  | .immediatelyBefore234 => 90000
  | .asAmendedBy234 => 84000

/-- §503(a). A floor satisfied on the measurement needs no exception. Below the floor,
    established lawful construction invokes the exception; unknown status is not a failure or pass. -/
def housingCeilingAt (edition : CeilingEdition) (height : Option Nat)
    (lawfullyConstructed : Option Bool) : HousingDimension :=
  match height with
  | some h =>
    if housingCeilingMinimum edition ≤ h then .meets
    else match lawfullyConstructed with
      | some true => .exceptionApplies
      | some false => .fails
      | none => .unresolved
  | none =>
    if lawfullyConstructed == some true then .exceptionApplies else .unresolved

/-- §503(b)'s sleeping-only area floor, in thousandths of a square foot.
    Do not apply this isolated formula to mixed-use or guest rooms with cooking. -/
def housingSleepingFloor (occupants : Nat) : Nat := 70000 + 50000 * (occupants - 2)

def housingCountedSleepers (isFamily : Bool) (people : SleepingOccupants) : Nat :=
  if isFamily then people.sixOrOlder else people.sixOrOlder + people.underSix

/-- If family status is unknown, use the interval from excluding every under-six
    sleeper to including every one. A result is decisive only if both endpoints agree. -/
def housingSleepingAreaAt (area : Option Nat) (occupants : Option SleepingOccupants)
    (familyWithMinors : Option Bool) : HousingDimension :=
  match area, occupants with
  | none, _ => .unresolved
  | some a, none => if a < housingSleepingFloor 0 then .fails else .unresolved
  | some a, some people =>
    match familyWithMinors with
    | some family => if housingSleepingFloor (housingCountedSleepers family people) ≤ a then .meets else .fails
    | none =>
      if a < housingSleepingFloor (housingCountedSleepers true people) then .fails
      else if housingSleepingFloor (housingCountedSleepers false people) ≤ a then .meets
      else .unresolved

/-- §503(d) consumes the area test, not ceiling height. Outside the explicit positive
    trigger, this evaluator does not say a refusal is permissible under any law. -/
def housingOccupancyGroundAt (sleeping : HousingDimension) (coveredRefusal : Option Bool)
    (otherAreaConditions : Option Bool) : OccupancyGround :=
  match coveredRefusal, sleeping, otherAreaConditions with
  | some false, _, _ => .triggerNotShown
  | some true, .meets, some true => .modeledTrigger
  | some true, .fails, _ => .triggerNotShown
  | _, .outsideScope, _ => .outsideScope
  | _, _, _ => .unresolved

def housingAt (facts : HousingFacts) : HousingResult :=
  match facts.domain, housingCeilingEdition facts.day with
  | .outsideScope, _ => ⟨none, .outsideScope, .outsideScope, .outsideScope⟩
  | .existingSleepingOnly, some edition =>
    let a := housingSleepingAreaAt facts.areaMilliSquareFeet facts.sleepingOccupants facts.familyWithMinorChildren
    ⟨some edition, housingCeilingAt edition facts.ceilingMilliInches facts.legallyConstructedAsSuch, a,
      housingOccupancyGroundAt a facts.coveredOccupancyOnlyRefusal facts.otherRelevantAreaConditionsEstablished⟩
  | _, _ => ⟨none, .unresolved, .unresolved, .unresolved⟩

/-- Synthetic problem: 84 in, 70 ft², two occupants six or older, one younger child.
    No lawful-construction exception, a covered occupancy-only refusal, and the
    rest of the required area predicates are stipulated, not inferred from one room. -/
def housingStaleAnswerFacts (day : Nat) (familyWithMinors : Option Bool := some true) : HousingFacts :=
  ⟨day, .existingSleepingOnly, some 84000, some false, some 70000, some ⟨2, 1⟩,
    familyWithMinors, some true, some true⟩

theorem housingSignedRevisionSwitch :
    housingCeilingEdition 20261204 = some .immediatelyBefore234 ∧
    housingCeilingEdition 20261205 = some .asAmendedBy234 ∧
    housingCeilingEdition 20261210 = none := by decide

theorem housingCeilingNewPassExactly (height : Nat) :
    housingCeilingAt .asAmendedBy234 (some height) (some false) = .meets ↔ 84000 ≤ height := by
  by_cases h : 84000 ≤ height <;> simp [housingCeilingAt, housingCeilingMinimum, h]

theorem housingLawfulExceptionIsNotNumericPass :
    housingCeilingAt .asAmendedBy234 (some 83999) (some true) = .exceptionApplies ∧
    housingCeilingAt .asAmendedBy234 (some 83999) none = .unresolved ∧
    housingCeilingAt .asAmendedBy234 (some 83999) (some false) = .fails := by decide

theorem housingSleepingFloorMonotone {a b : Nat} (h : a ≤ b) :
    housingSleepingFloor a ≤ housingSleepingFloor b := by
  exact Nat.add_le_add_left (Nat.mul_le_mul_left _ (Nat.sub_le_sub_right h _)) _

/-- Soundness of decisive findings under unknown family classification:
    neither pass nor fail may change if that missing fact is supplied. -/
theorem housingResolvedUnknownAreaAgreesWithBoth (area : Nat) (p : SleepingOccupants)
    (family : Bool) (r : HousingDimension)
    (decisive : r = .meets ∨ r = .fails)
    (reported : housingSleepingAreaAt (some area) (some p) none = r) :
    housingSleepingAreaAt (some area) (some p) (some family) = r := by
  have order :
      housingSleepingFloor (housingCountedSleepers true p) ≤
      housingSleepingFloor (housingCountedSleepers false p) := by
    apply housingSleepingFloorMonotone
    simp [housingCountedSleepers]
  by_cases lo : area < housingSleepingFloor (housingCountedSleepers true p)
  · have hi : area < housingSleepingFloor (housingCountedSleepers false p) := Nat.lt_of_lt_of_le lo order
    have eq : HousingDimension.fails = r := by simpa [housingSleepingAreaAt, lo] using reported
    cases family <;> simp [housingSleepingAreaAt, Nat.not_le_of_lt lo, Nat.not_le_of_lt hi, ← eq]
  · by_cases hi : housingSleepingFloor (housingCountedSleepers false p) ≤ area
    · have meetsLo := Nat.le_trans order hi
      have eq : HousingDimension.meets = r := by simpa [housingSleepingAreaAt, lo, hi] using reported
      cases family <;> simp [housingSleepingAreaAt, meetsLo, hi, ← eq]
    · have eq : HousingDimension.unresolved = r := by simpa [housingSleepingAreaAt, lo, hi] using reported
      rcases decisive with hm | hf
      · rw [hm] at eq
        cases eq
      · rw [hf] at eq
        cases eq

theorem housingFamilyExclusionChangesTrigger :
    (housingAt (housingStaleAnswerFacts 20261205 (some true))).occupancyGround = .modeledTrigger ∧
    (housingAt (housingStaleAnswerFacts 20261205 (some false))).occupancyGround = .triggerNotShown ∧
    (housingAt (housingStaleAnswerFacts 20261205 none)).occupancyGround = .unresolved := by decide

theorem housingOccupancyGroundIndependentOfCeiling (facts : HousingFacts)
    (height : Option Nat) (lawful : Option Bool) :
    (housingAt { facts with ceilingMilliInches := height, legallyConstructedAsSuch := lawful }).occupancyGround =
      (housingAt facts).occupancyGround := by
  cases hd : facts.domain <;> cases hv : housingCeilingEdition facts.day <;> simp [housingAt, hd, hv]

theorem housingRemainingAreaNotProvenDoesNotBecomePermission :
    (housingAt { housingStaleAnswerFacts 20261205 with
                  otherRelevantAreaConditionsEstablished := none }).occupancyGround = .unresolved := by decide

/-- Nonvacuity: same room and refusal facts, adjacent dates. Only the amended
    numerical clause changes its result. Neither a height failure nor a stale height
    answer withdraws the occupancy-only protection when the area premises are met. -/
theorem housingStaleAnswerSeparatingWitness :
    housingAt (housingStaleAnswerFacts 20261204) =
      ⟨some .immediatelyBefore234, .fails, .meets, .modeledTrigger⟩ ∧
    housingAt (housingStaleAnswerFacts 20261205) =
      ⟨some .asAmendedBy234, .meets, .meets, .modeledTrigger⟩ ∧
    housingCeilingAt .immediatelyBefore234 (some 84000) (some false) = .fails := by decide

theorem housingOutsideModeledClassNotJudged :
    housingAt { housingStaleAnswerFacts 20261205 with domain := .outsideScope } =
      ⟨none, .outsideScope, .outsideScope, .outsideScope⟩ := by decide

end SanFranciscoLaw
