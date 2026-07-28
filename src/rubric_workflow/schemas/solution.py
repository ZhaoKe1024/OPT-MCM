from __future__ import annotations

from pydantic import BaseModel

from rubric_workflow.schemas.common import EvidenceItem


class SolverMetadata(BaseModel):
    solver_name: str | None = None
    solver_version: str | None = None
    run_id: str | None = None
    tags: list[str] = []


class ProblemUnderstanding(BaseModel):
    objectives: list[str] = []
    constraints: list[str] = []
    assumptions: list[str] = []


class ModelingPlan(BaseModel):
    chosen_subproblems: list[str] = []
    rationale: str | None = None
    alternatives_considered: list[str] = []


class Formalization(BaseModel):
    variables: list[str] = []
    objective: str | None = None
    constraints: list[str] = []


class MethodSpec(BaseModel):
    family: str | None = None
    algorithm: str | None = None
    rationale: str | None = None


class ValidationSpec(BaseModel):
    performed: bool = False
    types: list[str] = []
    details: str | None = None


class InterpretationSpec(BaseModel):
    practical_implications: list[str] = []
    limitations: list[str] = []
    future_improvements: list[str] = []


class SolutionSummary(BaseModel):
    main_approach: str | None = None
    method_tags: list[str] = []
    claimed_strengths: list[str] = []
    self_reported_weaknesses: list[str] = []


class SolutionPackage(BaseModel):
    solution_id: str
    summary: SolutionSummary = SolutionSummary()
    problem_understanding: ProblemUnderstanding = ProblemUnderstanding()
    modeling_plan: ModelingPlan = ModelingPlan()
    formalization: Formalization = Formalization()
    method: MethodSpec = MethodSpec()
    results: list[str] = []
    validation: ValidationSpec = ValidationSpec()
    interpretation: InterpretationSpec = InterpretationSpec()
    evidence_map: list[EvidenceItem] = []


class SolutionSubmission(BaseModel):
    submission_id: str
    problem_id: str
    solver_metadata: SolverMetadata = SolverMetadata()
    revision_of: str | None = None
    consumed_feedback_ids: list[str] = []
    solution_package: SolutionPackage
