#!/usr/bin/env python3
"""Opt-in red team: the public rule's theorems must reject plausible wrong implementations."""
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "SanFranciscoLaw" / "HousingRule.lean"

MUTATIONS = (
    ("stale 90-inch floor", "  | .asAmendedBy234 => 84000", "  | .asAmendedBy234 => 90000",
     "housingCeilingNewPassExactly"),
    ("switch a day late", "else if day < revision.effective then", "else if day ≤ revision.effective then",
     "housingSignedRevisionSwitch"),
    ("count the excluded child", "  if isFamily then people.sixOrOlder else people.sixOrOlder + people.underSix",
     "  if isFamily then people.sixOrOlder + people.underSix else people.sixOrOlder + people.underSix",
     "housingFamilyExclusionChangesTrigger"),
    ("let failed ceiling excuse occupancy-based refusal",
     "      housingOccupancyGroundAt a facts.coveredOccupancyOnlyRefusal facts.otherRelevantAreaConditionsEstablished⟩",
     """      if housingCeilingAt edition facts.ceilingMilliInches facts.legallyConstructedAsSuch = .fails then
        .triggerNotShown else
        housingOccupancyGroundAt a facts.coveredOccupancyOnlyRefusal facts.otherRelevantAreaConditionsEstablished⟩""",
     "housingStaleAnswerSeparatingWitness"),
)


def run(path):
    return subprocess.run(["lake", "env", "lean", str(path)], cwd=ROOT, capture_output=True, text=True)


def main():
    source = MODEL.read_text(encoding="utf-8")
    original = run(MODEL)
    if original.returncode:
        sys.exit(original.stdout + original.stderr)
    with TemporaryDirectory(prefix="sf-housing-mutants-") as tmp:
        for index, (description, before, after, expected) in enumerate(MUTATIONS):
            if source.count(before) != 1:
                sys.exit(f"Mutation fixture stale: {description}")
            mutant = source.replace(before, after)
            path = Path(tmp) / f"HousingMutant{index}.lean"
            path.write_text(mutant, encoding="utf-8")
            result = run(path)
            diagnostics = result.stdout + result.stderr
            line_numbers = (int(n) for n in re.findall(r"\.lean:(\d+):\d+: error:", diagnostics))
            affected = set()
            for line in line_numbers:
                names = re.findall(r"^theorem (\w+)", "\n".join(mutant.splitlines()[:line]), re.MULTILINE)
                if names:
                    affected.add(names[-1])
            if not result.returncode or expected not in affected:
                sys.exit(f"Mutation not rejected by {expected}: {description}\n{diagnostics}")
            print(f"Rejected {description}: {expected}")


if __name__ == "__main__":
    main()
