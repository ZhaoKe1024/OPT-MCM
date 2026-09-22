from __future__ import annotations

from rubric_workflow.schemas import (
    AbstractionLift,
    CanonicalizedProposal,
    Criterion,
    Dimension,
    FusionArtifact,
    RefinementProposal,
    Rubric,
    RubricProvenance,
)


class RubricFusionService:
    """
    Phase-4 fusion service.

    This service performs three lightweight steps:
    1. Canonicalize accepted proposals by target criterion and deduplicate similar after-text.
    2. Lift method-local phrasing toward obligation-oriented wording.
    3. Produce a fused rubric that preserves the original rubric and augments criteria
       with variant/failure/truthfulness information inferred from proposals.
    """

    def fuse(self, rubric: Rubric, accepted_proposals: list[RefinementProposal]) -> FusionArtifact:
        self._raw_proposals = accepted_proposals
        canonicalized = self._canonicalize(accepted_proposals)
        lifts = self._abstraction_lift(canonicalized)
        fused_rubric = self._apply_fusion(rubric, canonicalized, lifts)
        changed = self._substantive_change(rubric, fused_rubric)
        if not changed:
            fused_rubric = rubric
        return FusionArtifact(
            source_rubric_id=rubric.rubric_id,
            fused_rubric_id=fused_rubric.rubric_id,
            canonicalized_proposals=canonicalized,
            abstraction_lifts=lifts,
            fused_rubric=fused_rubric,
            notes=[
                "Fusion is coverage-preserving and keeps the original rubric structure auditable.",
                "Current implementation augments existing criteria instead of synthesizing new dimensions.",
                "Rubric version only advances when fusion introduces a substantive content change.",
            ],
        )

    def _canonicalize(self, proposals: list[RefinementProposal]) -> list[CanonicalizedProposal]:
        grouped: dict[tuple[str, str, str], CanonicalizedProposal] = {}
        for proposal in proposals:
            canonical_after = self._normalize_text(proposal.after)
            key = (proposal.target_criterion, proposal.operation, canonical_after)
            if key not in grouped:
                grouped[key] = CanonicalizedProposal(
                    proposal_id=f"canonical_{len(grouped) + 1:03d}",
                    target_criterion=proposal.target_criterion,
                    operation=proposal.operation,
                    canonical_after=canonical_after,
                    granularity_strategy=proposal.granularity_strategy,
                    merged_from=[proposal.proposal_id],
                )
            else:
                grouped[key].merged_from.append(proposal.proposal_id)
        return list(grouped.values())

    def _abstraction_lift(self, canonicalized: list[CanonicalizedProposal]) -> list[AbstractionLift]:
        lifts: list[AbstractionLift] = []
        for item in canonicalized:
            lifted = item.canonical_after
            lifted = lifted.replace("algorithm", "approach family")
            lifted = lifted.replace("named method", "surface method label")
            lifted = lifted.replace("acceptable variants", "equivalent obligation-satisfying variants")
            lifts.append(
                AbstractionLift(
                    target_criterion=item.target_criterion,
                    original_text=item.canonical_after,
                    lifted_text=lifted,
                    rationale="Lift proposal wording toward obligation-oriented and method-agnostic language.",
                )
            )
        return lifts

    def _apply_fusion(
        self,
        rubric: Rubric,
        canonicalized: list[CanonicalizedProposal],
        lifts: list[AbstractionLift],
    ) -> Rubric:
        lift_map = {lift.target_criterion: [] for lift in lifts}
        for lift in lifts:
            lift_map.setdefault(lift.target_criterion, []).append(lift)
        child_map, emergent_map = self._child_criteria_by_target(canonicalized, rubric)

        fused_dimensions: list[Dimension] = []
        for dimension in rubric.dimensions:
            fused_criteria: list[Criterion] = []
            for criterion in dimension.criteria:
                criterion_lifts = lift_map.get(criterion.criterion_id, [])
                fused_criteria.append(self._fuse_criterion(criterion, criterion_lifts))
                fused_criteria.extend(child_map.get(criterion.criterion_id, []))
            fused_criteria.extend(emergent_map.get(dimension.dimension_id, []))
            fused_dimensions.append(
                Dimension(
                    dimension_id=dimension.dimension_id,
                    name=dimension.name,
                    weight=dimension.weight,
                    criteria=fused_criteria,
                )
            )

        return Rubric(
            rubric_id=f"{rubric.rubric_id}_fused_v{rubric.provenance.version + 1}",
            dimensions=fused_dimensions,
            hard_constraints=self._merged_unique(
                rubric.hard_constraints,
                ["Equivalent valid approaches should remain scoreable after fusion."],
            ),
            provenance=RubricProvenance(
                source=f"{rubric.provenance.source}+fusion",
                version=rubric.provenance.version + 1,
            ),
        )

    def _substantive_change(self, original: Rubric, candidate: Rubric) -> bool:
        original_payload = original.model_dump(mode="json")
        candidate_payload = candidate.model_dump(mode="json")
        original_payload.pop("rubric_id", None)
        candidate_payload.pop("rubric_id", None)
        original_payload.pop("provenance", None)
        candidate_payload.pop("provenance", None)
        return original_payload != candidate_payload

    def _fuse_criterion(self, criterion: Criterion, lifts: list[AbstractionLift]) -> Criterion:
        acceptable_variants = list(criterion.acceptable_variants)
        failure_modes = list(criterion.failure_modes)
        truthfulness_notes = list(criterion.truthfulness_notes)

        for lift in lifts:
            lowered = lift.lifted_text.lower()
            if "equivalent" in lowered or "variant" in lowered or "alternative" in lowered:
                acceptable_variants = self._merged_unique(
                    acceptable_variants,
                    ["Equivalent obligation-satisfying variant"],
                )
            if "failure" in lowered or "unsupported" in lowered or "missing evidence" in lowered:
                failure_modes = self._merged_unique(
                    failure_modes,
                    ["Insufficient evidence for a claimed modeling obligation"],
                )
            truthfulness_notes = self._merged_unique(
                truthfulness_notes,
                [lift.lifted_text],
            )

        return Criterion(
            criterion_id=criterion.criterion_id,
            name=criterion.name,
            description=criterion.description,
            granularity_level=criterion.granularity_level,
            parent_criterion_id=criterion.parent_criterion_id,
            required_evidence=criterion.required_evidence,
            acceptable_variants=acceptable_variants,
            failure_modes=failure_modes,
            score_anchors=criterion.score_anchors,
            truthfulness_notes=truthfulness_notes,
        )

    def _child_criteria_by_target(self, canonicalized: list[CanonicalizedProposal], rubric: Rubric) -> tuple[dict[str, list[Criterion]], dict[str, list[Criterion]]]:
        proposal_lookup: dict[str, RefinementProposal] = {}
        # This method receives canonicalized proposals only, so child specs are
        # recovered from the merged proposal ids through a temporary attribute
        # populated by fuse before canonicalization.
        raw_proposals: list[RefinementProposal] = getattr(self, "_raw_proposals", [])
        for proposal in raw_proposals:
            proposal_lookup[proposal.proposal_id] = proposal

        children: dict[str, list[Criterion]] = {}
        emergent: dict[str, list[Criterion]] = {}
        existing_ids = {
            criterion.criterion_id
            for dimension in rubric.dimensions
            for criterion in dimension.criteria
        }
        existing_child_signatures = {
            self._criterion_signature(criterion)
            for dimension in rubric.dimensions
            for criterion in dimension.criteria
            if criterion.parent_criterion_id is not None
        }
        for item in canonicalized:
            target = self._find_criterion(rubric, item.target_criterion)
            if target is None:
                continue
            for proposal_id in item.merged_from:
                proposal = proposal_lookup.get(proposal_id)
                if proposal is None:
                    continue
                for index, child in enumerate(proposal.fine_grained_criteria, start=1):
                    signature = self._child_signature(child.name, child.required_evidence)
                    if signature in existing_child_signatures:
                        continue
                    existing_child_signatures.add(signature)
                    child_id = self._unique_child_id(item.target_criterion, index, existing_ids)
                    criterion = Criterion(
                        criterion_id=child_id,
                        name=child.name,
                        description=child.description,
                        granularity_level=target.granularity_level + 1 if child.placement_type == "derived_from_parent" else 1,
                        parent_criterion_id=item.target_criterion if child.placement_type == "derived_from_parent" else None,
                        required_evidence=child.required_evidence,
                        acceptable_variants=child.acceptable_variants,
                        failure_modes=child.failure_modes,
                        score_anchors=child.score_anchors,
                        truthfulness_notes=child.truthfulness_notes + ([child.granularity_rationale] if child.granularity_rationale else []),
                    )
                    if child.placement_type == "derived_from_parent":
                        children.setdefault(item.target_criterion, []).append(criterion)
                    else:
                        dimension_id = child.target_dimension_id or self._dimension_for_criterion(rubric, item.target_criterion)
                        if dimension_id is not None:
                            emergent.setdefault(dimension_id, []).append(criterion)
        return children, emergent

    @staticmethod
    def _criterion_signature(criterion: Criterion) -> str:
        return RubricFusionService._child_signature(criterion.name, criterion.required_evidence)

    @staticmethod
    def _child_signature(name: str, required_evidence: list[str]) -> str:
        normalized_evidence = "|".join(sorted(item.strip().lower() for item in required_evidence))
        return f"{name.strip().lower()}::{normalized_evidence}"

    @staticmethod
    def _find_criterion(rubric: Rubric, criterion_id: str):
        for dimension in rubric.dimensions:
            for criterion in dimension.criteria:
                if criterion.criterion_id == criterion_id:
                    return criterion
        return None

    @staticmethod
    def _dimension_for_criterion(rubric: Rubric, criterion_id: str) -> str | None:
        for dimension in rubric.dimensions:
            for criterion in dimension.criteria:
                if criterion.criterion_id == criterion_id:
                    return dimension.dimension_id
        return None

    @staticmethod
    def _unique_child_id(parent_id: str, index: int, existing_ids: set[str]) -> str:
        candidate = f"{parent_id}_F{index}"
        suffix = index
        while candidate in existing_ids:
            suffix += 1
            candidate = f"{parent_id}_F{suffix}"
        existing_ids.add(candidate)
        return candidate

    @staticmethod
    def _normalize_text(text: str) -> str:
        return " ".join(text.strip().split())

    @staticmethod
    def _merged_unique(existing: list[str], additions: list[str]) -> list[str]:
        merged = list(existing)
        seen = {item.lower() for item in merged}
        for item in additions:
            if item.lower() not in seen:
                merged.append(item)
                seen.add(item.lower())
        return merged
