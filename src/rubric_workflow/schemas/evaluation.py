from __future__ import annotations

from pydantic import BaseModel

from rubric_workflow.schemas.common import ConfidenceLevel


class CriterionResult(BaseModel):
    criterion_id: str
    score: int
    matched_evidence: list[str] = []
    missing_evidence: list[str] = []
    uncertainty: ConfidenceLevel = "medium"
    comment: str | None = None


class EvaluationRecord(BaseModel):
    evaluation_id: str
    submission_id: str
    solution_id: str
    problem_id: str
    rubric_id: str
    total_score: float
    dimension_scores: dict[str, float] = {}
    criterion_results: list[CriterionResult] = []
    global_flags: list[str] = []
