import Std

namespace SanFranciscoLaw

inductive DigestAssessment
  | meets | fails | unresolved | outsideScope
  deriving Repr, DecidableEq

structure DigestCheckResult where
  length : DigestAssessment
  transmission : DigestAssessment
  deriving Repr, DecidableEq

/--
Municipal Elections Code §515(b), (d), source:
https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_elections/0-0-0-202

`bodyWords` excludes the four subsection titles. `longerRequired` represents an
actual Ballot Simplification Committee determination grounded in complexity or
scope, not an inference from the proposed length. `daysAhead` is the supplied
whole-day lead time of transmission to the Director, or unknown. This model
does not judge format, readability, calculation of election deadlines, or
whether some other rule applies.
-/
def ballotDigestConditions (coveredMeasure : Bool) (bodyWords : Nat)
    (longerRequired : Option Bool) (daysAhead : Option Nat) : DigestCheckResult :=
  if !coveredMeasure then ⟨.outsideScope, .outsideScope⟩
  else ⟨
      if bodyWords ≤ 300 then .meets
      else match longerRequired with
        | some true => .meets
        | some false => .fails
        | none => .unresolved,
      match daysAhead with
      | none => .unresolved
      | some days => if 85 ≤ days then .meets else .fails
    ⟩

theorem digestNoExceptionLengthExactly (words : Nat) :
    (ballotDigestConditions true words (some false) (some 85)).length =
      .meets ↔ words ≤ 300 := by
  by_cases h : words ≤ 300 <;> simp [ballotDigestConditions, h]

theorem digestTransmissionExactly (days : Nat) :
    (ballotDigestConditions true 300 none (some days)).transmission =
      .meets ↔ 85 ≤ days := by
  by_cases h : 85 ≤ days <;> simp [ballotDigestConditions, h]

theorem digestExactBoundariesMeet :
    ballotDigestConditions true 300 (some false) (some 85) = ⟨.meets, .meets⟩ := by decide

theorem digestBothFailWithoutException :
    ballotDigestConditions true 301 (some false) (some 84) = ⟨.fails, .fails⟩ := by decide

theorem digestExceptionNeverExcusesLateness :
    ballotDigestConditions true 301 (some true) (some 84) = ⟨.meets, .fails⟩ := by decide

theorem digestUnknownDoesNotBecomePermission :
    ballotDigestConditions true 301 none none = ⟨.unresolved, .unresolved⟩ := by decide

theorem digestOutsideScopeNotJudged :
    ballotDigestConditions false 300 (some true) (some 85) = ⟨.outsideScope, .outsideScope⟩ := by decide

end SanFranciscoLaw
