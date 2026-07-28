from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

PlacementType = Literal["derived_from_parent", "emergent_in_dimension"]


class FineGrainedCriterionSpec(BaseModel):
    name: str
    description: str
    placement_type: PlacementType = "derived_from_parent"
    target_dimension_id: str | None = None
    parent_criterion_id: str | None = None
    required_evidence: list[str] = []
    acceptable_variants: list[str] = []
    failure_modes: list[str] = []
    score_anchors: dict[str, str] = {}
    truthfulness_notes: list[str] = []
    granularity_rationale: str | None = None


class CandidateScoringPoint(BaseModel):
    label: str
    rationale: str
    supporting_signals: list[str] = []
    required_evidence: list[str] = []
    extraction_source: str
    suggested_dimension_id: str | None = None
    placement_type: PlacementType = "emergent_in_dimension"
