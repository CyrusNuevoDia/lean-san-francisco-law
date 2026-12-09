import SanFranciscoLaw

open SanFranciscoLaw

def usage : String :=
  "sf-law audit [--strict]\n" ++
  "sf-law coverage\n" ++
  "sf-law lookup <catalogue-key | section-key | enactment-number | Board-file>\n" ++
  "sf-law examples\n" ++
  "sf-law case agenda <accessible-physical-hours|absent> <website-hours|absent>\n" ++
  "sf-law case bag <cents-per-bag>\n" ++
  "sf-law case cat <leash-inches|absent> <box|no-box>\n" ++
  "sf-law case digest <body-words> <days-ahead|unknown> <required|not-required|unknown>"

def conditionText : Condition → String
  | .meets => "meets modeled condition"
  | .fails => "fails modeled condition"
  | .outsideScope => "outside modeled conditions"

def digestText : DigestAssessment → String
  | .meets => "meets"
  | .fails => "fails"
  | .unresolved => "unresolved"
  | .outsideScope => "outside scope"

def optionalBool (s : String) : Option (Option Bool) :=
  match s with
  | "required" => some (some true)
  | "not-required" => some (some false)
  | "unknown" => some none
  | _ => none

def printOrdinance (o : Ordinance) : IO Unit := do
  IO.println s!"{o.number}  Board file {o.file}  Effective field: {o.effectiveAsListed}"
  IO.println o.document

def lookup (key : String) : IO UInt32 := do
  if let some p := provisions.find? (fun p => p.key == key) then
    IO.println s!"Selected provision: {p.citation}"
    IO.println s!"Container: {p.container}"
    IO.println p.url
    return 0
  else if let some n := navigation.find? (fun n => n.key == key) then
    IO.println s!"Catalogue row: {n.key}  Position: {n.position}  Marker: {n.disposition}"
    if let some v := volumes.find? (fun v => v.key == n.volume) then IO.println v.url
    return 0
  else if let some v := volumes.find? (fun v => v.key == key) then
    IO.println v.title
    IO.println v.url
    return 0
  else
    match enactments.filter (fun o => o.number == key || o.file == key) with
    | [] =>
      IO.eprintln s!"Not in the frozen snapshots or selected sections: {key}"
      return 2
    | rows =>
      for o in rows do printOrdinance o
      return 0

def audit (strict : Bool) : IO UInt32 := do
  IO.println s!"Official publisher overview, 2026 S-97: {volumes.length} collections; {navigation.length} navigation entries."
  IO.println s!"Board of Supervisors ordinance index snapshots: {enactments.length} records across 2025 and 2026."
  IO.println s!"Selected provision records: {provisions.length}. Selected references: {citationEdges.length}."
  let structuralOK :=
    strictlyIncreasing (navigation.map NavNode.key) &&
    strictlyIncreasing (enactments.map Ordinance.number) &&
    containersResolve navigation provisions &&
    citationEdges.all (edgeResolves provisions)
  IO.println s!"Structural keys and selected citation targets: {if structuralOK then "PASS" else "FAIL"}."
  let mut mismatches := 0
  for claim in publisherClaims do
    match reconcile enactments claim with
    | .agrees board =>
        IO.println s!"MATCH      {claim.key}: Board and publisher {board} / file {claim.file}"
    | .wrongExistingNumber board other =>
        mismatches := mismatches + 1
        IO.println s!"MISMATCH   {claim.key}: publisher {claim.number} / file {claim.file}; Board {board} / file {claim.file}; publisher number belongs to file {other}."
    | .numberNotInBoardSnapshot board =>
        mismatches := mismatches + 1
        IO.println s!"UNMATCHED  {claim.key}: publisher {claim.number} not in this Board snapshot; Board file maps to {board}."
    | .fileNotInBoardSnapshot =>
        mismatches := mismatches + 1
        IO.println s!"UNMATCHED  {claim.key}: file {claim.file} not in this Board snapshot."
    | .ambiguousFile =>
        mismatches := mismatches + 1
        IO.println s!"AMBIGUOUS  {claim.key}: file {claim.file} has multiple Board rows."
  IO.println s!"Observed publisher-versus-Board mismatches: {mismatches}. Not a finding about legal validity."
  if !structuralOK then return 1
  if strict && mismatches != 0 then return 3
  return 0

def optionalNat (s : String) : Option (Option Nat) :=
  if s == "absent" then some none else s.toNat?.map some

def examples : IO Unit := do
  IO.println s!"Regular-agenda physical 72h / website 72h: {conditionText (regularAgendaTiming true (some 72) (some 72))}"
  IO.println s!"Regular-agenda physical 80h / website 71h: {conditionText (regularAgendaTiming true (some 80) (some 71))}"
  IO.println s!"Ordinary covered bag, 25 cents: {conditionText (checkoutBagMinimum .ordinaryCoveredSale 25)}"
  IO.println s!"Ordinary covered bag, 24 cents: {conditionText (checkoutBagMinimum .ordinaryCoveredSale 24)}"
  IO.println s!"Covered park cat, 72-inch leash without box: {conditionText (parkCatRestraint true (some 72) false)}"
  IO.println s!"Covered park cat, 73-inch leash without box: {conditionText (parkCatRestraint true (some 73) false)}"
  IO.println "Fictional facts, discrete slice of each cited rule, not legal advice."

def printCase (result : Condition) : IO UInt32 := do
  IO.println (conditionText result)
  return 0

def badInput : IO UInt32 := do
  IO.eprintln usage
  return 64

def reportCoverage : IO Unit := do
  IO.println s!"Historical Charter 16.108 printed windows: 2001-06-30 => {repr (headingsAt charter16108PrintedWindows 20010630)}; 2001-07-01 => {repr (headingsAt charter16108PrintedWindows 20010701)}."
  IO.println s!"Housing selected effective changes beyond overview cutoff: 2026-12-04: {repr (laterEffectiveInScope housingOverviewThrough 20261204 housingLaterSignedRecords)}"
  IO.println s!"Housing selected effective changes beyond overview cutoff: 2026-12-05: {repr (laterEffectiveInScope housingOverviewThrough 20261205 housingLaterSignedRecords)}"
  IO.println s!"Housing section-specific title-page cutoff leaves these selected records later: {repr (laterEffectiveInScope housingTitlePageThrough observationDay housingLaterSignedRecords)}"
  IO.println "Comparisons of frozen source metadata, not findings about what the consolidated body says."

def main : List String → IO UInt32
  | ["audit"] => audit false
  | ["coverage"] => do reportCoverage; return 0
  | ["audit", "--strict"] => audit true
  | ["lookup", key] => lookup key
  | ["examples"] => do examples; return 0
  | ["case", "agenda", physical, web] =>
      match optionalNat physical, optionalNat web with
      | some p, some w => printCase (regularAgendaTiming true p w)
      | _, _ => badInput
  | ["case", "bag", price] =>
      match price.toNat? with
      | some cents => printCase (checkoutBagMinimum .ordinaryCoveredSale cents)
      | none => badInput
  | ["case", "cat", leash, carrier] =>
      match optionalNat leash, carrier with
      | some length, "box" => printCase (parkCatRestraint true length true)
      | some length, "no-box" => printCase (parkCatRestraint true length false)
      | _, _ => badInput
  | ["case", "digest", words, days, extension] =>
      match words.toNat?, (if days == "unknown" then some none else days.toNat?.map some), optionalBool extension with
      | some w, some d, some e => do
        let r := ballotDigestConditions true w e d
        IO.println s!"Length: {digestText r.length}; transmission: {digestText r.transmission}."
        return 0
      | _, _, _ => badInput
  | [] | ["--help"] => do IO.println usage; return 0
  | _ => badInput
