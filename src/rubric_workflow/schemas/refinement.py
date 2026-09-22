from __future__ import annotations

from pydantic import BaseModel

from rubric_workflow.schemas.common import CaseType, RefinementOperation
from rubric_workflow.schemas.evolution import CandidateScoringPoint, FineGrainedCriterionSpec


class CounterexampleCase(BaseModel):
    case_id: str
    type: CaseType
    submission_id: str
    solution_id: str
    rubric_id: str
    symptom: str
    suspected_cause: str
    evidence: list[str] = []


class RefinementProposal(BaseModel):
    proposal_id: str
    target_criterion: str
    operation: RefinementOperation
    motivation_case_ids: list[str] = []
    before: str
    after: str
    risk_analysis: list[str] = []
    truthfulness_checks: list[str] = []
    granularity_strategy: str | None = None
    candidate_scoring_points: list[CandidateScoringPoint] = []
    fine_grained_criteria: list[FineGrainedCriterionSpec] = []
