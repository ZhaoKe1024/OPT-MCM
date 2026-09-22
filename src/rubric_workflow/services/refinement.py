from __future__ import annotations

import json
from pathlib import Path

from rubric_workflow.schemas import (
    CandidateScoringPoint,
    CounterexampleCase,
    EvaluationRecord,
    FineGrainedCriterionSpec,
    RefinementProposal,
    Rubric,
    SolutionPackage,
    SolutionSubmission,
    SolverFeedback,
)
from rubric_workflow.services.env import load_app_config
from rubric_workflow.services.llm_client import LLMClientError, OpenAICompatibleClient


DEFAULT_REFINEMENT_SYSTEM_PROMPT = """You refine mathematical modeling rubrics from coarse criteria into finer obligation-level criteria.
The refinement must be method-agnostic and truthfulness-preserving.
Prefer split-first obligation refinement: split a coarse criterion into smaller criteria based on evidence obligations, acceptable variants, and failure modes.
Only produce local changes to the target criterion, not full rubric rewrites.
Allowed operations are split, generalize, and tighten, but every proposal must include fine_grained_criteria.
Return only valid JSON."""


def _max_granularity_level(rubric: Rubric) -> int:
    levels = [
        criterion.granularity_level
        for dimension in rubric.dimensions
        for criterion in dimension.criteria
    ]
    return max(levels, default=0)


def _rubric_granularity_snapshot(rubric: Rubric) -> dict:
    criteria = [
        criterion
        for dimension in rubric.dimensions
        for criterion in dimension.criteria
    ]
    by_level: dict[int, int] = {}
    coarse_multi_obligation: list[dict[str, object]] = []
    for criterion in criteria:
        by_level[criterion.granularity_level] = by_level.get(criterion.granularity_level, 0) + 1
        if criterion.granularity_level == 0 and len(criterion.required_evidence) >= 2:
            coarse_multi_obligation.append(
                {
                    "criterion_id": criterion.criterion_id,
                    "name": criterion.name,
                    "required_evidence_count": len(criterion.required_evidence),
                }
            )
    return {
        "total_criteria": len(criteria),
        "max_granularity_level": _max_granularity_level(rubric),
        "criteria_by_granularity_level": by_level,
        "coarse_multi_obligation_criteria": coarse_multi_obligation[:10],
    }


def _round_refinement_policy(round_index: int, rubric: Rubric) -> dict:
    max_level = _max_granularity_level(rubric)
    if round_index <= 1:
        return {
            "round_index": round_index,
            "stage_name": "Round 1: coarse-to-structured",
            "target_granularity_band": "0 -> 1",
            "primary_goal": "Split broad coarse criteria into a few auditable child criteria that each capture a major evidence obligation.",
            "preferred_target_profile": [
                "granularity_level = 0",
                "required_evidence contains 2 or more distinct obligations",
                "criterion likely mixes understanding, deliverable, or validation obligations",
            ],
            "expected_child_pattern": [
                "Prefer 3-4 child criteria.",
                "Each child should isolate one major obligation bundle.",
                "Do not try to atomize every detail in round 1.",
            ],
            "anchor_policy": "Keep anchors simple but make partial vs full credit more auditable than the parent.",
            "anti_patterns": [
                "Do not restate the parent in 3 synonymous children.",
                "Do not produce only one child.",
                "Do not create children tied to answer-specific numbers or named algorithms.",
            ],
            "quota_hint": {"min_child_criteria": 3, "max_child_criteria": 4},
            "should_force_progress": max_level < 1,
        }
    if round_index == 2:
        return {
            "round_index": round_index,
            "stage_name": "Round 2: obligation separation",
            "target_granularity_band": "1 -> 2 where justified",
            "primary_goal": "Split mixed child criteria or still-coarse parent criteria into narrower, auditable evidence checks.",
            "preferred_target_profile": [
                "criterion still has 2 or more required_evidence items",
                "criterion attracted missing_evidence or medium/high uncertainty",
                "criterion still mixes file delivery, feasibility, and validation into one score",
            ],
            "expected_child_pattern": [
                "Prefer 2-3 children per targeted criterion.",
                "Each child should usually test one explicit obligation.",
                "Prefer derived_from_parent unless a truly cross-dimensional obligation emerges.",
            ],
            "anchor_policy": "Clarify what earns low, partial, and full credit in a way an evaluator can apply with less inference.",
            "anti_patterns": [
                "Do not keep children as broad as the parent.",
                "Do not create ornamental children with vague evidence like 'quality' or 'soundness' only.",
            ],
            "quota_hint": {"min_child_criteria": 2, "max_child_criteria": 3},
            "should_force_progress": max_level < 2,
        }
    if round_index == 3:
        return {
            "round_index": round_index,
            "stage_name": "Round 3: atomic auditability",
            "target_granularity_band": "2 -> 3 selectively",
            "primary_goal": "Atomize only the remaining ambiguous or dispute-prone obligations so that scoring becomes evidence-slot driven.",
            "preferred_target_profile": [
                "criterion still bundles multiple checks",
                "criterion has repeated scoring ambiguity across revisions",
                "criterion needs explicit distinction between claim, evidence, and verification",
            ],
            "expected_child_pattern": [
                "Prefer 2-3 tightly scoped children.",
                "Children should be near-atomic and auditable.",
                "At this round, required_evidence should usually be one explicit evidence slot or one narrow check.",
            ],
            "anchor_policy": "Anchors should separate absent evidence, partial evidence, and complete evidence with minimal evaluator guesswork.",
            "anti_patterns": [
                "Do not explode the rubric into redundant micro-checks.",
                "Do not split criteria that are already atomic enough.",
            ],
            "quota_hint": {"min_child_criteria": 2, "max_child_criteria": 3},
            "should_force_progress": max_level < 3,
        }
    return {
        "round_index": round_index,
        "stage_name": "Round 4+: precision tightening",
        "target_granularity_band": "stabilize and selectively tighten",
        "primary_goal": "Only refine unresolved ambiguity, missing failure modes, or under-specified anchors without causing rubric bloat.",
        "preferred_target_profile": [
            "criteria with persistent ambiguity",
            "criteria missing anti-superficial checks",
            "criteria whose children overlap too much",
        ],
        "expected_child_pattern": [
            "Prefer 1-2 highly targeted children, or tighten existing criteria.",
            "Use split only when it materially improves auditability.",
        ],
        "anchor_policy": "Prioritize scoring precision and de-duplication over adding more criteria.",
        "anti_patterns": [
            "Do not refine for the sake of refining.",
            "Do not duplicate existing child criteria under new names.",
        ],
        "quota_hint": {"min_child_criteria": 1, "max_child_criteria": 2},
        "should_force_progress": False,
    }


def _eligible_refinement_cases(cases: list[CounterexampleCase]) -> list[CounterexampleCase]:
    """
    Only refine from concrete mismatch cases.

    This prevents "refine because the rubric looks coarse" drift and keeps the
    workflow aligned with counterexample-driven local changes.
    """
    eligible: list[CounterexampleCase] = []
    seen: set[str] = set()
    for case in cases:
        if case.type not in {"good_but_undervalued", "bad_but_overvalued", "ambiguous_scoring"}:
            continue
        if not case.evidence and len(case.suspected_cause.strip()) < 20:
            continue
        key = f"{case.submission_id}::{case.type}::{case.suspected_cause.strip().lower()}"
        if key in seen:
            continue
        seen.add(key)
        eligible.append(case)
    return eligible


class BaselineRubricRefiner:
    def propose(
        self,
        rubric: Rubric,
        cases: list[CounterexampleCase],
        submissions: list[SolutionSubmission] | None = None,
        solutions: list[SolutionPackage] | None = None,
        evaluations: list[EvaluationRecord] | None = None,
        feedbacks: list[SolverFeedback] | None = None,
        round_index: int = 1,
    ) -> list[RefinementProposal]:
        proposals: list[RefinementProposal] = []
        cases = _eligible_refinement_cases(list(cases))
        if not cases:
            return proposals
        context = self._build_context(submissions or [], solutions or [], evaluations or [], feedbacks or [])
        for index, case in enumerate(cases, start=1):
            proposals.append(self._proposal_from_case(index, rubric, case, context.get(case.submission_id, {})))
        return proposals

    def _proposal_from_case(self, index: int, rubric: Rubric, case: CounterexampleCase, context: dict) -> RefinementProposal:
        operation = self._operation_for_case(case.type)
        before = "Existing criterion may be too coarse for this case."
        after = self._after_text(case)
        target_criterion = self._choose_target_criterion(rubric, case, context)
        target = target_criterion.criterion_id if target_criterion is not None else self._choose_target_criterion_id_fallback(rubric)
        scoring_points = self._candidate_scoring_points(rubric, context, case, target_criterion)
        return RefinementProposal(
            proposal_id=f"proposal_{index:03d}",
            target_criterion=target,
            operation=operation,
            motivation_case_ids=[case.case_id],
            before=before,
            after=after,
            risk_analysis=self._risk_analysis(case.type),
            truthfulness_checks=[
                "Verify the refinement preserves correctness obligations.",
                "Verify the refinement does not require a named algorithm.",
            ],
            granularity_strategy=self._granularity_strategy(case.type),
            candidate_scoring_points=scoring_points,
            fine_grained_criteria=self._fine_grained_criteria(rubric, target, case, scoring_points),
        )

    @staticmethod
    def _build_context(
        submissions: list[SolutionSubmission],
        solutions: list[SolutionPackage],
        evaluations: list[EvaluationRecord],
        feedbacks: list[SolverFeedback],
    ) -> dict[str, dict]:
        context: dict[str, dict] = {}
        for submission, solution in zip(submissions, solutions):
            context.setdefault(submission.submission_id, {})["submission"] = submission
            context.setdefault(submission.submission_id, {})["solution"] = solution
        for evaluation in evaluations:
            context.setdefault(evaluation.submission_id, {})["evaluation"] = evaluation
        for feedback in feedbacks:
            context.setdefault(feedback.submission_id, {})["feedback"] = feedback
        return context

    @staticmethod
    def _choose_target_criterion_id_fallback(rubric: Rubric) -> str:
        for dimension in rubric.dimensions:
            if dimension.criteria:
                return dimension.criteria[0].criterion_id
        return "unknown"

    def _choose_target_criterion(self, rubric: Rubric, case: CounterexampleCase, context: dict):
        solution: SolutionPackage | None = context.get("solution")
        candidate_text_parts = [case.symptom, case.suspected_cause, " ".join(case.evidence)]
        if solution is not None:
            candidate_text_parts.extend(
                [
                    solution.summary.main_approach or "",
                    " ".join(solution.summary.method_tags),
                    " ".join(item.slot for item in solution.evidence_map),
                    " ".join(solution.problem_understanding.objectives),
                    " ".join(solution.problem_understanding.constraints),
                    " ".join(solution.validation.types),
                ]
            )
        candidate_tokens = {
            token
            for token in " ".join(candidate_text_parts).lower().replace("_", " ").split()
            if len(token) >= 4
        }
        best = None
        best_score = -1
        for dimension in rubric.dimensions:
            for criterion in dimension.criteria:
                tokens = {
                    token
                    for token in " ".join(
                        [
                            criterion.name,
                            criterion.description,
                            " ".join(criterion.required_evidence),
                            " ".join(criterion.acceptable_variants),
                        ]
                    ).lower().replace("_", " ").split()
                    if len(token) >= 4
                }
                score = len(candidate_tokens & tokens)
                if {"validation", "sensitivity", "robustness"} & candidate_tokens and {"validation", "formulation", "constraints", "objective"} & tokens:
                    score += 1
                if score > best_score:
                    best_score = score
                    best = criterion
        return best

    @staticmethod
    def _operation_for_case(case_type: str) -> str:
        mapping = {
            "good_but_undervalued": "split",
            "bad_but_overvalued": "tighten",
            "ambiguous_scoring": "split",
        }
        return mapping.get(case_type, "split")

    @staticmethod
    def _after_text(case: CounterexampleCase) -> str:
        if case.type == "good_but_undervalued":
            return "Split the coarse criterion into evidence-obligation subcriteria while preserving equivalent valid approaches."
        if case.type == "bad_but_overvalued":
            return "Add missing failure modes or explicit evidence requirements that block superficial credit."
        return "Split the coarse criterion into narrower obligation-level subcriteria with clearer anchors."

    @staticmethod
    def _risk_analysis(case_type: str) -> list[str]:
        if case_type == "good_but_undervalued":
            return ["Fine-grained split could accidentally add method bias if child criteria mention specific algorithms."]
        if case_type == "bad_but_overvalued":
            return ["Tightening could overfit to one observed failure mode and unfairly penalize alternative methods."]
        return ["Splitting could increase rubric complexity without increasing discrimination enough."]

    @staticmethod
    def _granularity_strategy(case_type: str) -> str:
        if case_type == "bad_but_overvalued":
            return "tighten_by_failure_mode"
        return "split_by_evidence_obligation"

    def _candidate_scoring_points(self, rubric: Rubric, context: dict, case: CounterexampleCase, target_criterion=None) -> list[CandidateScoringPoint]:
        solution: SolutionPackage | None = context.get("solution")
        evaluation: EvaluationRecord | None = context.get("evaluation")
        points: list[CandidateScoringPoint] = []

        if solution is not None and solution.evidence_map and target_criterion is not None and case.type == "good_but_undervalued":
            target_tokens = {
                token
                for token in " ".join(
                    [
                        target_criterion.name,
                        target_criterion.description,
                        " ".join(target_criterion.required_evidence),
                    ]
                ).lower().replace("_", " ").split()
                if len(token) >= 4
            }
            for evidence in solution.evidence_map:
                evidence_tokens = {
                    token
                    for token in f"{evidence.slot} {evidence.evidence_text}".lower().replace("_", " ").split()
                    if len(token) >= 4
                }
                if not (target_tokens & evidence_tokens):
                    continue
                suggested_dimension_id = self._infer_dimension_id(rubric, evidence.slot)
                points.append(
                    CandidateScoringPoint(
                        label=f"Evidence slot: {evidence.slot}",
                        rationale="The evaluated answer contains a reusable evidence slot aligned with the targeted rubric obligation.",
                        supporting_signals=[evidence.evidence_text],
                        required_evidence=[evidence.slot],
                        extraction_source="solution.evidence_map",
                        suggested_dimension_id=suggested_dimension_id,
                        placement_type="emergent_in_dimension",
                    )
                )
                if len(points) >= 2:
                    break

        if solution is not None and solution.validation.performed and case.type != "good_but_undervalued":
            points.append(
                CandidateScoringPoint(
                    label="Validation evidence",
                    rationale="The answer includes validation work that should be separately rewardable when relevant.",
                    supporting_signals=solution.validation.types + ([solution.validation.details] if solution.validation.details else []),
                    required_evidence=["Validation method", "Validation result or interpretation"],
                    extraction_source="solution.validation",
                    suggested_dimension_id=self._infer_dimension_id(rubric, "validation robustness sensitivity"),
                    placement_type="emergent_in_dimension",
                )
            )

        if evaluation is not None:
            for result in evaluation.criterion_results:
                result_target = self._find_criterion(rubric, result.criterion_id)
                for missing in result.missing_evidence[:2]:
                    points.append(
                        CandidateScoringPoint(
                            label=f"Missing evidence: {missing}",
                            rationale="Evaluation identified a missing evidence obligation that should be made explicit.",
                            supporting_signals=[result.criterion_id, result.comment or ""],
                            required_evidence=[missing],
                            extraction_source="evaluation.missing_evidence",
                            suggested_dimension_id=self._dimension_for_criterion(rubric, result.criterion_id),
                            placement_type="derived_from_parent" if result_target is not None else "emergent_in_dimension",
                        )
                    )

        return self._dedupe_scoring_points(points)

    def _infer_dimension_id(self, rubric: Rubric, signal: str) -> str | None:
        signal_tokens = {token for token in signal.lower().replace("_", " ").split() if len(token) >= 4}
        best_dimension_id = None
        best_score = -1
        for dimension in rubric.dimensions:
            dim_tokens = {token for token in dimension.name.lower().split() if len(token) >= 4}
            for criterion in dimension.criteria:
                dim_tokens.update(token for token in criterion.name.lower().replace("_", " ").split() if len(token) >= 4)
                dim_tokens.update(token for token in criterion.description.lower().replace("_", " ").split() if len(token) >= 4)
                dim_tokens.update(token for item in criterion.required_evidence for token in item.lower().replace("_", " ").split() if len(token) >= 4)
            overlap = len(signal_tokens & dim_tokens)
            semantic_bonus = 0
            if signal_tokens & {"validation", "robustness", "sensitivity", "sanity"} and dim_tokens & {"validation", "robustness", "modeling"}:
                semantic_bonus += 2
            if signal_tokens & {"objective", "goal", "constraint", "constraints"} and dim_tokens & {"understanding", "objective", "constraint"}:
                semantic_bonus += 2
            score = overlap + semantic_bonus
            if score > best_score:
                best_score = score
                best_dimension_id = dimension.dimension_id
        return best_dimension_id or (rubric.dimensions[0].dimension_id if rubric.dimensions else None)

    @staticmethod
    def _dimension_for_criterion(rubric: Rubric, criterion_id: str) -> str | None:
        for dimension in rubric.dimensions:
            for criterion in dimension.criteria:
                if criterion.criterion_id == criterion_id:
                    return dimension.dimension_id
        return None

    @staticmethod
    def _dedupe_scoring_points(points: list[CandidateScoringPoint]) -> list[CandidateScoringPoint]:
        deduped: list[CandidateScoringPoint] = []
        seen: set[str] = set()
        for point in points:
            key = f"{point.label.lower()}::{','.join(item.lower() for item in point.required_evidence)}"
            if key in seen:
                continue
            seen.add(key)
            deduped.append(point)
        return deduped[:5]

    def _fine_grained_criteria(
        self,
        rubric: Rubric,
        target_id: str,
        case: CounterexampleCase,
        scoring_points: list[CandidateScoringPoint],
    ) -> list[FineGrainedCriterionSpec]:
        target = self._find_criterion(rubric, target_id)
        if target is None:
            return []

        child_specs: list[FineGrainedCriterionSpec] = []
        use_scoring_points = case.type == "good_but_undervalued"
        for point in scoring_points[:2] if use_scoring_points else []:
            child_specs.append(
                FineGrainedCriterionSpec(
                    name=f"{target.name} - {point.label}",
                    description=f"Assess whether the solution provides defensible evidence for this extracted scoring point: {point.rationale}",
                    placement_type="derived_from_parent" if point.placement_type == "derived_from_parent" else "emergent_in_dimension",
                    target_dimension_id=point.suggested_dimension_id or self._dimension_for_criterion(rubric, target_id),
                    parent_criterion_id=target_id if point.placement_type == "derived_from_parent" else None,
                    required_evidence=point.required_evidence,
                    acceptable_variants=target.acceptable_variants,
                    failure_modes=[
                        "The answer mentions the point but gives no concrete supporting evidence.",
                        "The answer uses method labels without satisfying the underlying obligation.",
                    ],
                    score_anchors=target.score_anchors,
                    truthfulness_notes=[
                        "This scoring point was internalized from evaluated answer evidence or feedback.",
                        "Score equivalent approaches if they satisfy the same obligation.",
                        "Do not require any specific named algorithm.",
                    ],
                    granularity_rationale=f"Internalized from {point.extraction_source}: {point.rationale}",
                )
            )

        evidence_items = target.required_evidence or [target.description]
        for index, evidence in enumerate(evidence_items[:3], start=1):
            child_specs.append(
                FineGrainedCriterionSpec(
                    name=f"{target.name} - evidence obligation {index}",
                    description=f"Assess whether the solution provides defensible evidence for: {evidence}.",
                    placement_type="derived_from_parent",
                    target_dimension_id=self._dimension_for_criterion(rubric, target_id),
                    parent_criterion_id=target_id,
                    required_evidence=[evidence],
                    acceptable_variants=target.acceptable_variants,
                    failure_modes=[
                        f"Claims {evidence} but provides no concrete supporting evidence.",
                        "Uses method names or polished wording without satisfying the modeling obligation.",
                    ],
                    score_anchors=target.score_anchors,
                    truthfulness_notes=[
                        "Score equivalent approaches if they satisfy the same evidence obligation.",
                        "Do not require any specific named algorithm.",
                    ],
                    granularity_rationale=f"Created from {case.type} to make the coarse criterion auditable at evidence-obligation level.",
                )
            )

        if case.type == "bad_but_overvalued":
            child_specs.append(
                FineGrainedCriterionSpec(
                    name=f"{target.name} - anti-superficiality check",
                    description="Assess whether the submission gives enough concrete evidence to avoid superficial credit.",
                    placement_type="derived_from_parent",
                    target_dimension_id=self._dimension_for_criterion(rubric, target_id),
                    parent_criterion_id=target_id,
                    required_evidence=["Concrete evidence tied to the claimed modeling obligation"],
                    acceptable_variants=target.acceptable_variants,
                    failure_modes=target.failure_modes + ["Only states a method label or conclusion without supporting evidence."],
                    score_anchors=target.score_anchors,
                    truthfulness_notes=[
                        "Do not award credit for surface form alone.",
                        "Do not penalize valid alternative methods if evidence is concrete.",
                    ],
                    granularity_rationale="Created to tighten a rubric gap that may over-credit hollow answers.",
                )
            )

        return child_specs[:5]

    @staticmethod
    def _find_criterion(rubric: Rubric, criterion_id: str):
        for dimension in rubric.dimensions:
            for criterion in dimension.criteria:
                if criterion.criterion_id == criterion_id:
                    return criterion
        return None


class LLMBasedRubricRefiner:
    def __init__(
        self,
        dotenv_path: str = ".env",
        system_prompt: str | None = None,
        system_prompt_path: str = "configs/prompts/refinement_coarse_to_fine.txt",
    ):
        config = load_app_config(dotenv_path)
        self.client = OpenAICompatibleClient(config.llm)
        if system_prompt is not None:
            self.system_prompt = system_prompt
        else:
            prompt_file = Path(system_prompt_path)
            self.system_prompt = prompt_file.read_text(encoding="utf-8") if prompt_file.exists() else DEFAULT_REFINEMENT_SYSTEM_PROMPT

    def propose(
        self,
        rubric: Rubric,
        cases: list[CounterexampleCase],
        submissions: list[SolutionSubmission] | None = None,
        solutions: list[SolutionPackage] | None = None,
        evaluations: list[EvaluationRecord] | None = None,
        feedbacks: list[SolverFeedback] | None = None,
        round_index: int = 1,
    ) -> list[RefinementProposal]:
        context = BaselineRubricRefiner._build_context(submissions or [], solutions or [], evaluations or [], feedbacks or [])
        cases = _eligible_refinement_cases(list(cases))
        if not cases:
            return []
        proposals: list[RefinementProposal] = []
        for index, case in enumerate(cases, start=1):
            proposals.append(self._propose_for_case(index, rubric, case, context.get(case.submission_id, {}), round_index))
        return proposals

    def _propose_for_case(self, index: int, rubric: Rubric, case: CounterexampleCase, context: dict, round_index: int) -> RefinementProposal:
        baseline = BaselineRubricRefiner()
        preferred_operation = BaselineRubricRefiner._operation_for_case(case.type)
        target_criterion = baseline._choose_target_criterion(rubric, case, context)
        target_id = target_criterion.criterion_id if target_criterion is not None else BaselineRubricRefiner._choose_target_criterion_id_fallback(rubric)
        candidate_points = baseline._candidate_scoring_points(rubric, context, case, target_criterion)
        round_policy = _round_refinement_policy(round_index, rubric)
        rubric_snapshot = _rubric_granularity_snapshot(rubric)
        user_prompt = json.dumps(
            {
                "task": "Propose one local refinement for one counterexample case.",
                "round_context": round_policy,
                "rubric_granularity_snapshot": rubric_snapshot,
                "rubric": rubric.model_dump(mode="json"),
                "counterexample_case": case.model_dump(mode="json"),
                "evaluated_answer_context": {
                    "submission": context.get("submission").model_dump(mode="json") if context.get("submission") else None,
                    "solution_package": context.get("solution").model_dump(mode="json") if context.get("solution") else None,
                    "evaluation": context.get("evaluation").model_dump(mode="json") if context.get("evaluation") else None,
                    "feedback": context.get("feedback").model_dump(mode="json") if context.get("feedback") else None,
                },
                "candidate_scoring_points": [point.model_dump(mode="json") for point in candidate_points],
                "target_selection_hints": {
                    "preferred_target_criterion": target_id,
                    "reason": "Prefer the criterion most implicated by the case, but override it if another criterion better matches the round granularity policy and the case evidence.",
                },
                "preferred_operation": preferred_operation,
                "allowed_operations": ["split", "generalize", "tighten"],
                "required_output_schema": {
                    "target_criterion": "string",
                    "operation": "split|generalize|tighten",
                    "before": "string",
                    "after": "string",
                    "risk_analysis": ["string"],
                    "truthfulness_checks": ["string"],
                    "granularity_strategy": "string",
                    "candidate_scoring_points": [
                        {
                            "label": "string",
                            "rationale": "string",
                            "supporting_signals": ["string"],
                            "required_evidence": ["string"],
                            "extraction_source": "string",
                            "suggested_dimension_id": "string|null",
                            "placement_type": "derived_from_parent|emergent_in_dimension"
                        }
                    ],
                    "fine_grained_criteria": [
                        {
                            "name": "string",
                            "description": "string",
                            "placement_type": "derived_from_parent|emergent_in_dimension",
                            "target_dimension_id": "string|null",
                            "parent_criterion_id": "string|null",
                            "required_evidence": ["string"],
                            "acceptable_variants": ["string"],
                            "failure_modes": ["string"],
                            "score_anchors": {"0": "string", "1": "string"},
                            "truthfulness_notes": ["string"],
                            "granularity_rationale": "string"
                        }
                    ],
                },
                "instructions": [
                    "Use a local refinement only.",
                    "Do not rewrite the full rubric.",
                    "Avoid method-specific bias.",
                    "Preserve correctness obligations.",
                    "Read round_context first and follow that round's granularity target.",
                    "Refine toward progressively finer auditability across rounds rather than producing the same granularity every round.",
                    "Prefer targeting the lowest-granularity criterion that still bundles multiple obligations and is relevant to the case.",
                    "Prefer splitting a coarse criterion into 2-4 evidence-obligation child criteria, but obey round_context quota_hint if it is narrower.",
                    "Each child criterion must be method-agnostic and evidence-based.",
                    "Each child criterion should test a distinct obligation; avoid near-duplicate children.",
                    "By round 2+, a child criterion should usually have one primary evidence obligation, not a bag of loosely related checks.",
                    "Internalize defensible candidate_scoring_points from the evaluated answer when they express a reusable scoring obligation.",
                    "A candidate scoring point may either refine the parent criterion or emerge as a new fine-grained criterion in another dimension if that is more appropriate.",
                    "Do not internalize answer-specific facts, numeric results, or named algorithms as requirements.",
                    "Do not generate children that merely paraphrase the parent without increasing scoring precision.",
                    "If the rubric is still mostly coarse, prefer a split proposal over tighten/generalize unless the case clearly demands otherwise.",
                    "Each child criterion must contain required_evidence, acceptable_variants, failure_modes, score_anchors, and truthfulness_notes.",
                    self._case_type_instruction(case.type),
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
        response = self.client.chat_json(self.system_prompt, user_prompt)
        response_points = [
            CandidateScoringPoint.model_validate(item)
            for item in response.get("candidate_scoring_points", [])
        ] or candidate_points
        fine_grained = [
            FineGrainedCriterionSpec.model_validate(item)
            for item in response.get("fine_grained_criteria", [])
        ]
        proposal = RefinementProposal(
            proposal_id=f"proposal_{index:03d}",
            target_criterion=str(response.get("target_criterion", target_id)),
            operation=str(response.get("operation", preferred_operation)),
            motivation_case_ids=[case.case_id],
            before=str(response.get("before", "Existing criterion may be too coarse for this case.")),
            after=str(response.get("after", BaselineRubricRefiner._after_text(case))),
            risk_analysis=[str(item) for item in response.get("risk_analysis", [])],
            truthfulness_checks=[str(item) for item in response.get("truthfulness_checks", [])],
            granularity_strategy=str(response.get("granularity_strategy", "split_by_evidence_obligation")),
            candidate_scoring_points=response_points,
            fine_grained_criteria=fine_grained,
        )
        if self._needs_baseline_fallback(proposal):
            return baseline._proposal_from_case(index, rubric, case, context)
        return proposal

    @staticmethod
    def _case_type_instruction(case_type: str) -> str:
        if case_type == "good_but_undervalued":
            return "This case indicates a likely false negative; prefer generalize or a narrow split that protects equivalent valid approaches."
        if case_type == "bad_but_overvalued":
            return "This case indicates a likely false positive; prefer tighten through failure modes or explicit evidence obligations."
        return "This case indicates scoring ambiguity; prefer a narrow split that separates mixed obligations without rubric explosion."

    @staticmethod
    def _needs_baseline_fallback(proposal: RefinementProposal) -> bool:
        if not proposal.fine_grained_criteria:
            return True
        if proposal.operation == "split" and len(proposal.fine_grained_criteria) < 2:
            return True
        return False


class AutoRubricRefiner:
    def __init__(self, dotenv_path: str = ".env"):
        self.dotenv_path = dotenv_path
        self.baseline = BaselineRubricRefiner()

    def propose(
        self,
        rubric: Rubric,
        cases: list[CounterexampleCase],
        submissions: list[SolutionSubmission] | None = None,
        solutions: list[SolutionPackage] | None = None,
        evaluations: list[EvaluationRecord] | None = None,
        feedbacks: list[SolverFeedback] | None = None,
        round_index: int = 1,
    ) -> list[RefinementProposal]:
        try:
            refiner = LLMBasedRubricRefiner(self.dotenv_path)
            return refiner.propose(rubric, cases, submissions, solutions, evaluations, feedbacks, round_index)
        except LLMClientError:
            return self.baseline.propose(rubric, cases, submissions, solutions, evaluations, feedbacks, round_index)
