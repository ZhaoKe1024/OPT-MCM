from __future__ import annotations

from pydantic import BaseModel, Field


class Criterion(BaseModel):
    criterion_id: str
    name: str
    description: str
    granularity_level: int = 0
    parent_criterion_id: str | None = None
    full_score: float = 0.0
    required_evidence: list[str] = []
    acceptable_variants: list[str] = []
    failure_modes: list[str] = []
    score_anchors: dict[str, str] = {}
    scoring_guidance: str = ""
    truthfulness_notes: list[str] = []


class Dimension(BaseModel):
    dimension_id: str
    name: str
    weight: float = Field(ge=0.0)
    criteria: list[Criterion] = []


class RubricProvenance(BaseModel):
    source: str
    version: int


class Rubric(BaseModel):
    rubric_id: str
    dimensions: list[Dimension]
    hard_constraints: list[str] = []
    provenance: RubricProvenance
