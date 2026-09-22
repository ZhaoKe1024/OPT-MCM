from __future__ import annotations

from rubric_workflow.schemas import RefinementProposal, Rubric


class TruthfulnessGuardrail:
    def validate(self, rubric: Rubric, proposal: RefinementProposal) -> tuple[bool, list[str]]:
        reasons: list[str] = []
        text = f"{proposal.before} {proposal.after}".lower()

        banned_patterns = [
            "must use",
            "only if use",
            "only when using",
            "must apply ahp",
            "must apply linear regression",
        ]
        for pattern in banned_patterns:
            if pattern in text:
                reasons.append(f"Potential method-specific bias detected: {pattern}")

        if proposal.operation not in {"split", "generalize", "tighten"}:
            reasons.append(f"Unsupported refinement operation: {proposal.operation}")

        if not proposal.fine_grained_criteria:
            reasons.append("Refinement must include fine_grained_criteria to guarantee coarse-to-fine evolution.")

        if proposal.operation == "split" and len(proposal.fine_grained_criteria) < 2:
            reasons.append("Split proposals should include at least two child criteria.")

        for child in proposal.fine_grained_criteria:
            if not child.required_evidence:
                reasons.append(f"Child criterion lacks required_evidence: {child.name}")
            if not child.failure_modes:
                reasons.append(f"Child criterion lacks failure_modes: {child.name}")
            if child.placement_type == "emergent_in_dimension" and not child.target_dimension_id:
                reasons.append(f"Emergent child criterion must declare target_dimension_id: {child.name}")
            if child.placement_type == "derived_from_parent" and child.parent_criterion_id not in {None, proposal.target_criterion}:
                reasons.append(f"Derived child criterion points to an unexpected parent: {child.name}")
            child_text = " ".join([child.name, child.description, " ".join(child.required_evidence), " ".join(child.truthfulness_notes)]).lower()
            banned_method_tokens = ["must use", "only if use", "ahp", "linear regression"]
            for token in banned_method_tokens:
                if token in child_text:
                    reasons.append(f"Child criterion may introduce method-specific bias: {child.name} contains {token}")

        if proposal.operation == "generalize" and not any(
            token in text for token in ["equivalent", "variant", "alternative", "same obligation", "same requirement"]
        ):
            reasons.append("Generalize proposals should explicitly justify how equivalent approaches remain scoreable.")

        if proposal.operation == "tighten" and not any(
            token in text for token in ["evidence", "failure", "missing", "unsupported", "validation", "constraint"]
        ):
            reasons.append("Tighten proposals should be grounded in missing evidence or a concrete failure mode.")

        target_exists = any(
            criterion.criterion_id == proposal.target_criterion
            for dimension in rubric.dimensions
            for criterion in dimension.criteria
        )
        if not target_exists:
            reasons.append(f"Target criterion does not exist in the rubric: {proposal.target_criterion}")

        if len(proposal.after.strip()) < 20:
            reasons.append("Refinement proposal is too short to be auditable.")

        return (len(reasons) == 0, reasons)
