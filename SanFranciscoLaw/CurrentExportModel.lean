namespace SanFranciscoLaw

/-- Counts from the offline publisher export projection, not legal conclusions. -/
structure CurrentExportSummary where
  collection : String
  destinations : Nat
  printedNumbers : Nat
  deletedMarkers : Nat
  reservedMarkers : Nat
  ordinanceTables : Nat
  ambiguousIdentifiers : Nat

structure CurrentExportWitness where
  collection : String
  anchorNumber : Nat
  printedNumber : Option String
  disposition : String

/-- The printed heading and the alternate anchor metadata are different fields. -/
structure CurrentExportDispute where
  collection : String
  anchorNumber : Nat
  printedNumber : String
  alternateAnchors : List String

def currentHasDispute (rows : List CurrentExportDispute) (collection : String)
    (anchorNumber : Nat) (printedNumber alternate : String) : Bool :=
  rows.any fun r => r.collection == collection && r.anchorNumber == anchorNumber &&
    r.printedNumber == printedNumber && r.alternateAnchors.contains alternate

def currentExportSummaryOk (row : CurrentExportSummary) : Bool :=
  decide (row.printedNumbers ≤ row.destinations ∧
    row.deletedMarkers + row.reservedMarkers + row.ordinanceTables ≤ row.destinations ∧
    row.ambiguousIdentifiers ≤ row.printedNumbers)

def currentRows (rows : List CurrentExportSummary) : Nat :=
  rows.foldl (fun total row => total + row.destinations) 0

def currentHasWitness (rows : List CurrentExportWitness) (collection : String)
    (anchorNumber : Nat) (printedNumber : Option String) (disposition : String) : Bool :=
  rows.any fun r => r.collection == collection && r.anchorNumber == anchorNumber &&
    r.printedNumber == printedNumber && r.disposition == disposition

theorem impossibleCurrentSummaryRejected :
    currentExportSummaryOk ⟨"sf_fixture", 5, 7, 0, 0, 0, 0⟩ = false := by decide

end SanFranciscoLaw
