namespace SanFranciscoLaw

/-- Closed vocabulary of historical heading kinds, not a current-law hierarchy. -/
inductive HistoricalKind where
  | numbered | localCodeCandidate | charterAppendix | amendmentInstruction
  deriving BEq, DecidableEq, Repr

inductive HistoricalGranularity where
  | printedId | baseSection
  deriving BEq, DecidableEq, Repr

inductive HistoricalMatchKind where
  | uniqueCandidate | ambiguousCandidate
  deriving BEq, DecidableEq, Repr

/-- Projection of an explicit reference, with the historical source marker. -/
structure HistoricalWitness where
  fromFile : String
  fromLine : Nat
  fromColumn : Nat
  citedGroup : String
  citedId : String
  granularity : HistoricalGranularity
  matchKind : HistoricalMatchKind
  deriving Repr

structure HistoricalHeading where
  group : String
  printedId : String
  line : Nat
  kind : HistoricalKind
  mentions : List HistoricalWitness
  deriving Repr

structure HistoricalSpan where
  sourceIndex : Nat
  sourceFile : String
  scanStart : Nat
  scanEnd : Nat
  firstLine : Nat
  lastLine : Nat
  count : Nat
  uniqueWitnessCount : Nat
  ambiguousWitnessCount : Nat
  deriving Repr

/-- Strict order of source lines; repeated printed IDs are intentionally permitted. -/
def linesAfter : Nat → List HistoricalHeading → Bool
  | _, [] => true
  | prev, row :: rest => decide (prev < row.line) && linesAfter row.line rest

def historicalIdChars (id : String) : List Char :=
  id.toList.map Char.toUpper

def historicalPrefix : List Char → List Char → Bool
  | [], _ => true
  | _ :: _, [] => false
  | x :: xs, y :: ys => x == y && historicalPrefix xs ys

/-- Only an explicitly matching municipal group and identifier qualify. A
base-section witness does not certify existence of the cited subsection. -/
def historicalWitnessOk (r : HistoricalHeading) (w : HistoricalWitness) : Bool :=
  !w.fromFile.isEmpty && decide (0 < w.fromLine ∧ 0 < w.fromColumn) &&
  w.citedGroup == r.group &&
  (match w.granularity with
    | .printedId => historicalIdChars w.citedId == historicalIdChars r.printedId
    | .baseSection => historicalPrefix (historicalIdChars r.printedId ++ ['(']) (historicalIdChars w.citedId))

def historicalMatchesCount (matchKind : HistoricalMatchKind) (rows : List HistoricalHeading) : Nat :=
  rows.foldl (fun total r => total + (r.mentions.filter (·.matchKind == matchKind)).length) 0

def historicalShardOk (span : HistoricalSpan) (groups : List String)
    (rows : List HistoricalHeading) : Bool :=
  decide (0 < span.scanStart ∧ span.scanStart ≤ span.firstLine ∧ span.lastLine ≤ span.scanEnd) &&
  decide (0 < span.count ∧ span.count = rows.length) &&
  (rows.head?.map HistoricalHeading.line == some span.firstLine) &&
  (rows.getLast?.map HistoricalHeading.line == some span.lastLine) &&
  rows.all (fun r => groups.contains r.group && !r.printedId.isEmpty &&
    r.mentions.all (historicalWitnessOk r)) &&
  linesAfter 0 rows &&
  historicalMatchesCount .uniqueCandidate rows == span.uniqueWitnessCount &&
  historicalMatchesCount .ambiguousCandidate rows == span.ambiguousWitnessCount

/-- Spans are ordered by source file, then by non-overlapping source-line intervals. -/
def historicalSpansOrdered : List HistoricalSpan → Bool
  | [] | [_] => true
  | a :: b :: rest =>
    (decide (a.sourceIndex < b.sourceIndex) ||
      (a.sourceIndex == b.sourceIndex && a.sourceFile == b.sourceFile &&
        a.scanStart == b.scanStart && a.scanEnd == b.scanEnd &&
        decide (a.lastLine < b.firstLine))) && historicalSpansOrdered (b :: rest)

def historicalCount (spans : List HistoricalSpan) : Nat :=
  spans.foldl (fun n s => n + s.count) 0

def historicalWitnessCount (kind : HistoricalMatchKind) (spans : List HistoricalSpan) : Nat :=
  spans.foldl (fun n s => n + (match kind with
    | .uniqueCandidate => s.uniqueWitnessCount
    | .ambiguousCandidate => s.ambiguousWitnessCount)) 0

theorem duplicateHistoricalSourceLineRejected :
    historicalShardOk ⟨0, "fixture", 1, 50, 10, 10, 2, 0, 0⟩ ["sf_admin"]
      [⟨"sf_admin", "1", 10, .numbered, []⟩, ⟨"sf_admin", "2", 10, .numbered, []⟩] = false := by decide

theorem outOfBoundsHistoricalHeadingRejected :
    historicalShardOk ⟨0, "fixture", 1, 50, 51, 51, 1, 0, 0⟩ ["sf_admin"]
      [⟨"sf_admin", "1", 51, .numbered, []⟩] = false := by decide

theorem otherHistoricalSourceGroupRejected :
    historicalShardOk ⟨0, "fixture", 1, 50, 5, 5, 1, 0, 0⟩ ["sf_admin"]
      [⟨"sf_health", "1", 5, .numbered, []⟩] = false := by decide

theorem overlappingHistoricalSpansRejected :
    historicalSpansOrdered
      [⟨0, "fixture", 1, 50, 10, 15, 2, 0, 0⟩, ⟨0, "fixture", 1, 50, 15, 16, 2, 0, 0⟩] = false := by decide

theorem repeatedPrintedIdAtDifferentSourceLinesRetained :
    historicalShardOk ⟨0, "fixture", 1, 50, 10, 11, 2, 0, 0⟩ ["sf_charter"]
      [⟨"sf_charter", "16.108", 10, .numbered, []⟩, ⟨"sf_charter", "16.108", 11, .numbered, []⟩] = true := by decide

theorem wrongGroupHistoricalWitnessRejected :
    historicalWitnessOk ⟨"sf_health", "67.7", 51, .numbered, []⟩
      ⟨"fixture", 100, 40, "sf_admin", "67.7", .printedId, .uniqueCandidate⟩ = false := by decide

theorem baseHistoricalWitnessCannotCountAsExactSubsection :
    historicalWitnessOk ⟨"sf_charter", "4.102", 227, .numbered, []⟩
      ⟨"fixture", 303, 225, "sf_charter", "4.102(2)", .printedId, .uniqueCandidate⟩ = false := by decide

theorem prefixCollisionIsNotAHistoricalBaseWitness :
    historicalWitnessOk ⟨"sf_charter", "4.10", 227, .numbered, []⟩
      ⟨"fixture", 303, 225, "sf_charter", "4.102(2)", .baseSection, .uniqueCandidate⟩ = false := by decide

end SanFranciscoLaw
