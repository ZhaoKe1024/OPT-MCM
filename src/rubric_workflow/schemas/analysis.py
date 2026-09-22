from __future__ import annotations

from pydantic import BaseModel, Field

from rubric_workflow.schemas.problem import ProblemSpec


class SourceFileRecord(BaseModel):
    relative_path: str
    role: str
    file_type: str
    size_bytes: int
    notes: str | None = None


class QuantitativeFact(BaseModel):
    name: str
    value: str
    unit: str | None = None
    description: str
    source: str | None = None


class CoordinateFrameSpec(BaseModel):
    name: str
    description: str


class QuestionAnalysis(BaseModel):
    question_id: str
    goal: str
    required_outputs: list[str] = Field(default_factory=list)
    key_constraints: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    suggested_evidence: list[str] = Field(default_factory=list)


class DeliverableArtifactSpec(BaseModel):
    file_name: str
    role: str
    format: str | None = None
    required_for_questions: list[str] = Field(default_factory=list)
    notes: str | None = None


class DeliverableSpec(BaseModel):
    submission_schema_path: str | None = None
    required_submission_fields: list[str] = Field(default_factory=list)
    template_artifacts: list[DeliverableArtifactSpec] = Field(default_factory=list)
    output_constraints: list[str] = Field(default_factory=list)


class BranchCandidate(BaseModel):
    branch_id: str
    label: str
    method_family: str
    prompt_focus: list[str] = Field(default_factory=list)
    required_evidence: list[str] = Field(default_factory=list)
    rationale: str
    risks: list[str] = Field(default_factory=list)


class TaskAnalysis(BaseModel):
    analysis_version: str = "1.0"
    problem_id: str
    title: str
    background: str
    primary_objective: str
    entities: list[str] = Field(default_factory=list)
    source_files: list[SourceFileRecord] = Field(default_factory=list)
    core_questions: list[QuestionAnalysis] = Field(default_factory=list)
    inputs: list[str] = Field(default_factory=list)
    outputs: list[str] = Field(default_factory=list)
    hard_constraints: list[str] = Field(default_factory=list)
    hidden_evaluation_obligations: list[str] = Field(default_factory=list)
    constants: list[QuantitativeFact] = Field(default_factory=list)
    coordinate_frames: list[CoordinateFrameSpec] = Field(default_factory=list)
    deliverable_spec: DeliverableSpec = Field(default_factory=DeliverableSpec)
    branch_candidates: list[BranchCandidate] = Field(default_factory=list)
    branch_prompt_requirements: list[str] = Field(default_factory=list)
    open_ambiguities: list[str] = Field(default_factory=list)
    analysis_notes: list[str] = Field(default_factory=list)


class ProblemAnalysisUpstream(BaseModel):
    problem_spec: ProblemSpec
    task_analysis: TaskAnalysis
