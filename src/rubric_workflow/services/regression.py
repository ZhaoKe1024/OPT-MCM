from __future__ import annotations

from rubric_workflow.schemas import EvaluationRecord, RefinementProposal


class RefinementRegressionValidator:
    """
    Phase-3 scaffold.

    This validator does not re-score with a new rubric yet, but it records
    which proposals would require historical regression testing and flags
    obviously risky situations.
    """

    def assess(self, evaluations: list[EvaluationRecord], proposals: list[RefinementProposal]) -> dict:
        high_uncertainty_count = sum(
            1
            for evaluation in evaluations
            for result in evaluation.criterion_results
            if result.uncertainty == "high"
        )
        return {
            "status": "scaffold",
            "historical_evaluation_count": len(evaluations),
            "proposal_count": len(proposals),
            "high_uncertainty_count": high_uncertainty_count,
            "notes": [
                "True regression validation will require re-scoring historical submissions under candidate rubric revisions.",
                "This scaffold records where future regression testing must be inserted.",
            ],
        }
