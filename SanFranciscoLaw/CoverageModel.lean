import SanFranciscoLaw.Model

namespace SanFranciscoLaw

/-- Date labels on both headings in the historical export, not retrospective legal advice.
A positive result selects an observed row. It does not establish real-world legal validity. -/
structure PrintedHeadingWindow where
  line : Nat
  first : Option Nat
  through : Option Nat
  deriving Repr, DecidableEq

/-- Date inputs are validated ISO calendar dates encoded as YYYYMMDD; no date arithmetic. -/
def printedWindowCovers (day : Nat) (w : PrintedHeadingWindow) : Bool :=
  (w.first.all (fun first => decide (first ≤ day))) && (w.through.all (fun last => decide (day ≤ last)))

def headingsAt (rows : List PrintedHeadingWindow) (day : Nat) : List Nat :=
  (rows.filter (printedWindowCovers day)).map PrintedHeadingWindow.line

structure SignedSectionAmendment where
  number : String
  boardFile : String
  sectionId : String
  effective : Nat
  pdfPage : Nat
  deriving Repr, DecidableEq

/-- Reports only selected signed records whose effective date falls after a
publisher headline cutoff and by the observation date. An empty result does not establish
that the code is current, that all amendments are known, or that texts match. -/
def laterEffectiveInScope
    (reportedThrough asOf : Nat) (rows : List SignedSectionAmendment) : List String :=
  (rows.filter fun r => decide (reportedThrough < r.effective ∧ r.effective ≤ asOf)).map
    SignedSectionAmendment.number

end SanFranciscoLaw
