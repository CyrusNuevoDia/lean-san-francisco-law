import SanFranciscoLaw.CoverageGenerated

namespace SanFranciscoLaw

theorem charterBeforeJuly2001SelectsEarlierPrintedRow :
    headingsAt charter16108PrintedWindows 20010630 = [1480] := by decide

theorem charterOnJuly2001SelectsLaterPrintedRow :
    headingsAt charter16108PrintedWindows 20010701 = [1495] := by decide

theorem housingOverviewOmitsTwoAlreadyEffectiveSelectedRecords :
    laterEffectiveInScope housingOverviewThrough observationDay housingLaterSignedRecords =
      ["0092-26", "0234-26"] := by decide

theorem housingSpecificHeadlineIncludesLastSelectedEffectiveDate :
    laterEffectiveInScope housingTitlePageThrough observationDay housingLaterSignedRecords = [] := by decide

theorem housingDayBeforeCeilingChangeDoesNotCountIt :
    laterEffectiveInScope housingOverviewThrough 20261204 housingLaterSignedRecords = ["0092-26"] := by decide

theorem housingOnCeilingChangeCountsIt :
    laterEffectiveInScope housingOverviewThrough 20261205 housingLaterSignedRecords =
      ["0092-26", "0234-26"] := by decide

end SanFranciscoLaw
