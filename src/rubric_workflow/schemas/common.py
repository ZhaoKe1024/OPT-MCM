from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

ConfidenceLevel = Literal["low", "medium", "high"]
CaseType = Literal["good_but_undervalued", "bad_but_overvalued", "ambiguous_scoring"]
RefinementOperation = Literal["split", "generalize", "tighten"]


class EvidenceItem(BaseModel):
    slot: str
    evidence_text: str
    source_section: str | None = None
    confidence: ConfidenceLevel = "medium"


class ScoreAnchor(BaseModel):
    score: int = Field(ge=0)
    description: str


class AuditNote(BaseModel):
    stage: str
    message: str
