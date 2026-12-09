import SanFranciscoLaw.Generated

namespace SanFranciscoLaw

-- Large literal tables require a larger checked reduction budget than tiny examples.
-- No native_decide, unsafe proof shortcut, external solver, or custom axiom.
set_option maxRecDepth 8192
set_option maxHeartbeats 4000000

theorem countsOfFrozenSnapshot :
    volumes.length = 19 ∧ navigation.length = 657 ∧ enactments.length = 514 ∧
    provisions.length = 5 ∧ citationEdges.length = 1 := by decide

theorem navigationKeysAreStrict :
    strictlyIncreasing (navigation.map NavNode.key) = true := by decide

theorem boardOrdinanceNumbersAreStrict :
    strictlyIncreasing (enactments.map Ordinance.number) = true := by decide

theorem selectedContainersExist :
    containersResolve navigation provisions = true := by decide

theorem selectedCitationTargetsExist :
    citationEdges.all (edgeResolves provisions) = true := by decide

theorem missingTargetDoesNotResolve :
    edgeResolves provisions ⟨"sf_environment:1703.5", "sf_environment:999999"⟩ = false := by decide

theorem overviewHousingPairPointsToDifferentFile :
    publisherClaims[0]?.map (reconcile enactments) = some (.wrongExistingNumber "0232-25" "251080") := by decide

theorem amendmentTableHousingPairMatchesBoard :
    publisherClaims[1]?.map (reconcile enactments) = some (.agrees "0232-25") := by decide

theorem generalOverviewPairMatchesBoard :
    publisherClaims[2]?.map (reconcile enactments) = some (.agrees "0227-26") := by decide

theorem capturedHeadingStatusIsNotFabricated :
    (navigation.find? (fun n => n.key == "sf_business:article:12-A")).map NavNode.disposition =
      some "repealed" := by decide

theorem agendaMeetsPreciselyWhenBothTimely (physical web : Nat) :
    regularAgendaTiming true (some physical) (some web) = .meets ↔ 72 ≤ physical ∧ 72 ≤ web := by
  simp [regularAgendaTiming]

theorem agendaExactly72Meets : regularAgendaTiming true (some 72) (some 72) = .meets := by decide
theorem agendaOneLateFails : regularAgendaTiming true (some 80) (some 71) = .fails := by decide
theorem agendaOnlyWebsiteFails : regularAgendaTiming true none (some 80) = .fails := by decide
theorem specialMeetingNotJudged : regularAgendaTiming false none none = .outsideScope := by decide

theorem ordinaryBagMeetsPreciselyAtThreshold (cents : Nat) :
    checkoutBagMinimum .ordinaryCoveredSale cents = .meets ↔ 25 ≤ cents := by
  simp [checkoutBagMinimum]

theorem ordinaryBag25Meets : checkoutBagMinimum .ordinaryCoveredSale 25 = .meets := by decide
theorem ordinaryBag24Fails : checkoutBagMinimum .ordinaryCoveredSale 24 = .fails := by decide
theorem assistanceNotJudged : checkoutBagMinimum .paidUsingStatutoryFoodAssistance 0 = .outsideScope := by decide

theorem catWithoutCarrierThreshold (inches : Nat) :
    parkCatRestraint true (some inches) false = .meets ↔ inches ≤ 72 := by
  simp [parkCatRestraint]

theorem catSixFootLeashMeets : parkCatRestraint true (some 72) false = .meets := by decide
theorem catLeashOneInchTooLongFails : parkCatRestraint true (some 73) false = .fails := by decide
theorem catCarrierOnlyMeets : parkCatRestraint true none true = .meets := by decide
theorem catNoRestraintFails : parkCatRestraint true none false = .fails := by decide

end SanFranciscoLaw
