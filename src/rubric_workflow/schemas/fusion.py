from __future__ import annotations

from pydantic import BaseModel

from rubric_workflow.schemas.rubric import Rubric


class CanonicalizedProposal(BaseModel):
    proposal_id: str
    target_criterion: str
    operation: str
    canonical_after: str
    granularity_strategy: str | None = None
    merged_from: list[str] = []


class AbstractionLift(BaseModel):
    target_criterion: str
    original_text: str
    lifted_text: str
    rationale: str


class FusionArtifact(BaseModel):
    source_rubric_id: str
    fused_rubric_id: str
    canonicalized_proposals: list[CanonicalizedProposal] = []
    abstraction_lifts: list[AbstractionLift] = []
    fused_rubric: Rubric
    notes: list[str] = []
