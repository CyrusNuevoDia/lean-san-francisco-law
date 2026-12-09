import Std

namespace SanFranciscoLaw

structure Volume where
  key : String
  title : String
  url : String
  deriving Repr, DecidableEq

structure NavNode where
  key : String
  volume : String
  position : Nat
  disposition : String
  deriving Repr, DecidableEq

structure Ordinance where
  number : String
  file : String
  effectiveAsListed : String
  document : String
  deriving Repr, DecidableEq

structure Provision where
  key : String
  container : String
  citation : String
  url : String
  deriving Repr, DecidableEq

structure CitationEdge where
  origin : String
  target : String
  deriving Repr, DecidableEq

structure PublisherClaim where
  key : String
  file : String
  number : String
  source : String
  deriving Repr, DecidableEq

inductive Reconciliation where
  | agrees (boardNumber : String)
  | wrongExistingNumber (boardNumber otherFile : String)
  | numberNotInBoardSnapshot (boardNumber : String)
  | fileNotInBoardSnapshot
  | ambiguousFile
  deriving Repr, DecidableEq

/-- Compare a published file-number pair with facts in the separate Board register.
An existing but wrong number is not a dangling citation. Neither result declares an ordinance invalid. -/
def reconcile (board : List Ordinance) (claim : PublisherClaim) : Reconciliation :=
  match board.filter (fun row => row.file == claim.file) with
  | [] => .fileNotInBoardSnapshot
  | [row] =>
    if row.number == claim.number then .agrees row.number
    else
      match board.find? (fun row => row.number == claim.number) with
      | some other => .wrongExistingNumber row.number other.file
      | none => .numberNotInBoardSnapshot row.number
  | _ => .ambiguousFile

/-- Indexed edge resolution is an observation about these selected provision records only. -/
def edgeResolves (provisions : List Provision) (edge : CitationEdge) : Bool :=
  (provisions.any fun p => p.key == edge.origin) &&
  (provisions.any fun p => p.key == edge.target)

def containersResolve (nodes : List NavNode) (provisions : List Provision) : Bool :=
  provisions.all (fun p => nodes.any (fun n => n.key == p.container))

def strictlyIncreasing : List String → Bool
  | [] | [_] => true
  | a :: b :: tail => decide (a < b) && strictlyIncreasing (b :: tail)

inductive Condition where
  | meets
  | fails
  | outsideScope
  deriving Repr, DecidableEq

/-- Admin §67.7(a), (c): only the two posting timing conditions for a regular meeting
of a covered policy body. The physical posting must already be in a freely accessible place.
`none` = confirmed absent, not "we have no evidence"; input hours are whole hours before start.
This does not model agenda contents, public comment, accessibility, or other rules. -/
def regularAgendaTiming (inScope : Bool) (accessiblePhysicalAhead websiteAhead : Option Nat) : Condition :=
  if !inScope then .outsideScope
  else
    match accessiblePhysicalAhead, websiteAhead with
    | some physical, some website => if 72 ≤ physical ∧ 72 ≤ website then .meets else .fails
    | _, _ => .fails

inductive BagContext where
  /-- Covered Store and covered point-of-sale bag after June 2020, no exception or waiver. -/
  | ordinaryCoveredSale
  | leftOverSitDownFood
  | paidUsingStatutoryFoodAssistance
  | qualifyingFreeReusablePromotion
  | waiverOrOther
  deriving Repr, DecidableEq

/-- Environment §1703.5(a): isolated minimum charge per eligible bag, in cents.
Exception cases are explicitly not judged by this model. Receipt and material rules are separate. -/
def checkoutBagMinimum (context : BagContext) (centsPerBag : Nat) : Condition :=
  match context with
  | .ordinaryCoveredSale => if 25 ≤ centsPerBag then .meets else .fails
  | _ => .outsideScope

/-- Park §5.03: assume a domestic cat in a park covered by this Code. Check the disjunction
at whole-inch resolution. The sufficiency of ventilation is a supplied fact, not inferred. -/
def parkCatRestraint (inScope : Bool) (leashInches : Option Nat) (adequateVentilatedBox : Bool) : Condition :=
  if !inScope then .outsideScope
  else if adequateVentilatedBox || (leashInches.any fun inches => decide (inches ≤ 72)) then .meets else .fails

end SanFranciscoLaw
