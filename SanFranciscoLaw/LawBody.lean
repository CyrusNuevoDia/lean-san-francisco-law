import Std

namespace SanFranciscoLaw

/-- Export observations; an unmarked section is not a legal-status determination. -/
inductive CapturedSectionStatus
  | unmarked | deletedAsMarked | reservedAsMarked | ordinanceList
  deriving Repr, DecidableEq

inductive BodyKind
  | paragraph | table | history | editorialNote | subheading | markedTombstone | other
  deriving Repr, DecidableEq

structure ExportPoint where
  line : Nat
  column : Nat
  deriving Repr, DecidableEq

/-- Digest identifies the exact local HTML bytes, not a live publisher revision. -/
structure LawSource where
  edition : String
  collection : String
  sourceUrl : String
  observedAt : String
  sha256 : String
  bounded : Bool
  deriving Repr, DecidableEq

structure PublisherContainer where
  recordId : String
  depth : Nat
  kind : String
  title : String
  point : ExportPoint
  deriving Repr, DecidableEq

/-- A visible table cell. Span values preserve the publisher's HTML grid hints. -/
structure BodyCell where
  text : String
  header : Bool
  rowSpan : Nat
  columnSpan : Nat
  deriving Repr, DecidableEq

structure LawBlock where
  kind : BodyKind
  recordId : Option String
  point : ExportPoint
  text : String
  /-- Explicit leading labels, then conservatively inferred parents. -/
  printedLabels : List String
  clausePath : List String
  tables : List (List (List BodyCell))
  deriving Repr, DecidableEq

structure CompiledSection where
  anchor : String
  subcode : Option String
  printedIdentifier : Option String
  alternateIdentifiers : List String
  identifierEvidence : String
  status : CapturedSectionStatus
  publisherUrl : String
  point : ExportPoint
  heading : String
  containers : List PublisherContainer
  blocks : List LawBlock
  deriving Repr, DecidableEq

def CompiledSection.atClause (provision : CompiledSection) (path : List String) : List LawBlock :=
  provision.blocks.filter (fun block => block.clausePath == path)

private def hasToken (needle : List Char) : List Char → List Char → Bool
  | [], acc => acc.reverse == needle
  | c :: rest, acc =>
      if c == ' ' then acc.reverse == needle || hasToken needle rest []
      else hasToken needle rest (c :: acc)

/-- Check an exact space-delimited token in normalized body text, without an opaque library matcher. -/
def LawBlock.hasWord (block : LawBlock) (word : String) : Bool :=
  !word.isEmpty && hasToken word.toList block.text.toList []

example : hasToken "300".toList "about 1300 words".toList [] = false := by decide

/-- All sections in a shard have this source and occur in the same document order. -/
structure LawShard where
  source : LawSource
  sections : List CompiledSection
  deriving Repr

end SanFranciscoLaw
