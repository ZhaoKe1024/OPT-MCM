from __future__ import annotations

from pydantic import BaseModel


class RoundSummary(BaseModel):
    round_index: int
    input_rubric_id: str
    output_rubric_id: str
    input_submission_count: int
    output_submission_count: int
    counterexamples: int
    accepted_proposals: int
    rejected_proposals: int
    fused: bool = False


class IterativeRunArtifact(BaseModel):
    run_id: str
    problem_id: str
    initial_rubric_id: str
    final_rubric_id: str
    total_rounds: int
    round_summaries: list[RoundSummary] = []
    stop_reason: str
    notes: list[str] = []
