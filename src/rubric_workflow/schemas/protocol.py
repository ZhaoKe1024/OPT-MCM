from __future__ import annotations

from pydantic import BaseModel

from rubric_workflow.schemas.evaluation import EvaluationRecord
from rubric_workflow.schemas.fusion import FusionArtifact
from rubric_workflow.schemas.refinement import CounterexampleCase, RefinementProposal
from rubric_workflow.schemas.solution import SolutionSubmission


class CriterionFeedback(BaseModel):
    criterion_id: str
    score: int
    strengths: list[str] = []
    weaknesses: list[str] = []
    missing_evidence: list[str] = []
    actionable_suggestions: list[str] = []


class SolverFeedback(BaseModel):
    feedback_id: str
    submission_id: str
    problem_id: str
    rubric_id: str
    total_score: float
    summary: str
    strengths: list[str] = []
    weaknesses: list[str] = []
    priority_fixes: list[str] = []
    criterion_feedback: list[CriterionFeedback] = []
    derived_from_evaluation_id: str


class RevisionRequest(BaseModel):
    request_id: str
    round_index: int
    submission_id: str
    problem_id: str
    current_solution_id: str
    feedback_id: str
    priority_fixes: list[str] = []
    expected_next_submission_id: str
    expected_revision_of: str


class RevisionHandoffBundle(BaseModel):
    bundle_id: str
    round_index: int
    problem_id: str
    source_rubric_id: str
    next_rubric_id: str
    requests: list[RevisionRequest] = []
    expected_submissions_path: str
    notes: list[str] = []


class IterationArtifact(BaseModel):
    run_id: str
    problem_id: str
    rubric_id: str
    submissions: list[SolutionSubmission] = []
    evaluations: list[EvaluationRecord] = []
    feedbacks: list[SolverFeedback] = []
    counterexamples: list[CounterexampleCase] = []
    accepted_proposals: list[RefinementProposal] = []
    rejected_proposals: list[dict] = []
    fusion: FusionArtifact | None = None
    revision_handoff: RevisionHandoffBundle | None = None
    notes: list[str] = []
