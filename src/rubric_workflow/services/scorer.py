from __future__ import annotations

import json
import os
import re

from rubric_workflow.schemas import CriterionResult, EvaluationRecord, Rubric, SolutionSubmission, SolutionPackage
from rubric_workflow.services.env import load_app_config
from rubric_workflow.services.llm_client import LLMClientError, OpenAICompatibleClient


DEFAULT_SCORING_SYSTEM_PROMPT = """You are an evidence-based rubric judge for mathematical modeling solutions.
Evaluate the whole rubric for one submission in one pass.
Use only the supplied rubric and solution package.
Do not reward named algorithms unless the criterion explicitly requires them.
Score according to the criterion score anchors and required evidence.
Return only valid JSON."""


class BaselineRubricScorer:
    """
    Deterministic fallback scorer used when LLM config is unavailable.
    """

    def score(self, rubric: Rubric, submission: SolutionSubmission, solution: SolutionPackage) -> EvaluationRecord:
        criterion_results: list[CriterionResult] = []
        dimension_scores: dict[str, float] = {}

        for dimension in rubric.dimensions:
            dim_score = 0.0
            for criterion in dimension.criteria:
                result = CriterionResult(
                    criterion_id=criterion.criterion_id,
                    score=0,
                    matched_evidence=[],
                    missing_evidence=criterion.required_evidence,
                    uncertainty="high",
                    comment="Baseline fallback scorer in use because no LLM config was available.",
                )
                criterion_results.append(result)
            dimension_scores[dimension.dimension_id] = dim_score

        return EvaluationRecord(
            evaluation_id=f"eval_{submission.submission_id}_{rubric.rubric_id}",
            submission_id=submission.submission_id,
            solution_id=solution.solution_id,
            problem_id=submission.problem_id,
            rubric_id=rubric.rubric_id,
            total_score=0.0,
            dimension_scores=dimension_scores,
            criterion_results=criterion_results,
            global_flags=["baseline_fallback_scoring"],
        )


class HeuristicRubricScorer:
    """
    Fast local scorer for structured protocol submissions.
    """

    FILE_PATTERN = re.compile(r"\.(xlsx|xls|csv|json|txt|md|png|jpg|jpeg)\b", re.IGNORECASE)

    def score(self, rubric: Rubric, submission: SolutionSubmission, solution: SolutionPackage) -> EvaluationRecord:
        criterion_results: list[CriterionResult] = []
        dimension_scores: dict[str, float] = {}
        total = 0.0

        for dimension in rubric.dimensions:
            dim_score = 0.0
            for criterion in dimension.criteria:
                result = self._score_criterion(criterion, solution)
                criterion_results.append(result)
                dim_score += result.score
            dimension_scores[dimension.dimension_id] = dim_score
            total += dim_score

        global_flags = ["heuristic_scoring"]
        if any(item.uncertainty == "high" for item in criterion_results):
            global_flags.append("high_uncertainty_present")

        return EvaluationRecord(
            evaluation_id=f"eval_{submission.submission_id}_{rubric.rubric_id}",
            submission_id=submission.submission_id,
            solution_id=solution.solution_id,
            problem_id=submission.problem_id,
            rubric_id=rubric.rubric_id,
            total_score=total,
            dimension_scores=dimension_scores,
            criterion_results=criterion_results,
            global_flags=global_flags,
        )

    def _score_criterion(self, criterion, solution: SolutionPackage) -> CriterionResult:
        structured_outputs = self._structured_output_strings(solution)
        signals = {
            "objectives": bool(solution.problem_understanding.objectives),
            "subproblems": bool(solution.modeling_plan.chosen_subproblems),
            "results": bool(solution.results),
            "constraints": bool(solution.problem_understanding.constraints or solution.formalization.constraints),
            "assumptions": bool(solution.problem_understanding.assumptions),
            "coordinate_units": self._has_coordinate_unit_signal(solution),
            "deliverable_rules": bool(structured_outputs or solution.evidence_map),
            "variables": bool(solution.formalization.variables),
            "objective_formal": bool(solution.formalization.objective),
            "executable_logic": bool(solution.method.rationale or solution.summary.main_approach or solution.evidence_map),
            "problem_specific": self._has_problem_specific_signal(solution),
            "template_alignment": bool(structured_outputs),
            "branch_alignment": self._has_branch_alignment_signal(solution),
            "validation": bool(solution.validation.performed or solution.validation.types or solution.validation.details),
            "limitations": bool(solution.interpretation.limitations),
            "sensitivity": self._has_sensitivity_signal(solution),
            "feasibility": self._has_feasibility_signal(solution),
        }

        if criterion.criterion_id == "D1_C1":
            groups = [
                ("Core task statement", signals["objectives"]),
                ("Subproblem breakdown", signals["subproblems"]),
                ("Target outputs or deliverables", signals["results"]),
            ]
        elif criterion.criterion_id == "D1_C2":
            groups = [
                ("Key constraints from the official statement", signals["constraints"]),
                ("Assumptions and scope choices", signals["assumptions"]),
                ("Coordinate, unit, or parameter consistency", signals["coordinate_units"]),
                ("Deliverable-specific execution rules", signals["deliverable_rules"]),
            ]
        elif criterion.criterion_id == "D2_C1":
            groups = [
                ("Variables or state definitions", signals["variables"]),
                ("Objective or scoring target", signals["objective_formal"]),
                ("Governing relations or executable logic", signals["executable_logic"]),
            ]
        elif criterion.criterion_id == "D2_C2":
            groups = [
                ("Question-specific grounding", signals["problem_specific"]),
                ("Physics/geometry/dynamics grounding", signals["problem_specific"]),
                ("Template or output-format alignment", signals["template_alignment"]),
            ]
        elif criterion.criterion_id == "D3_C1":
            groups = [
                ("Branch-direction implementation", signals["branch_alignment"]),
                ("Reuse trace across questions", signals["subproblems"] and signals["branch_alignment"]),
                ("Constraint inheritance or shared core", signals["constraints"] and signals["executable_logic"]),
            ]
        elif criterion.criterion_id == "D4_C1":
            groups = [
                ("Question-wise results", signals["results"]),
                ("Structured output files", bool(structured_outputs)),
                ("Template-compliant deliverables", signals["template_alignment"]),
            ]
        elif criterion.criterion_id == "D5_C1":
            groups = [
                ("Constraint or feasibility checks", signals["feasibility"]),
                ("Validation or reasonableness checks", signals["validation"]),
                ("Sensitivity/restart/robustness comparison", signals["sensitivity"]),
                ("Explicit limitation or risk notes", signals["limitations"]),
            ]
        else:
            groups = [(item, True) for item in criterion.required_evidence]

        matched = [label for label, ok in groups if ok]
        missing = [label for label, ok in groups if not ok]
        score = self._score_from_groups(groups)
        uncertainty = "low" if len(missing) <= 1 else "medium" if matched else "high"
        comment = self._build_comment(score, matched, missing)
        return CriterionResult(
            criterion_id=criterion.criterion_id,
            score=score,
            matched_evidence=matched,
            missing_evidence=missing or [],
            uncertainty=uncertainty,
            comment=comment,
        )

    @staticmethod
    def _score_from_groups(groups: list[tuple[str, bool]]) -> int:
        total = len(groups)
        hits = sum(1 for _, ok in groups if ok)
        if hits == 0:
            return 0
        if hits >= total:
            return 3
        if hits >= max(2, total - 1):
            return 2
        return 1

    @staticmethod
    def _build_comment(score: int, matched: list[str], missing: list[str]) -> str:
        if score == 3:
            return f"Structured evidence covers the main obligations: {', '.join(matched)}."
        if score == 2:
            return f"Most obligations are covered, but gaps remain: {', '.join(missing)}."
        if score == 1:
            return f"Only partial obligation coverage is visible. Missing: {', '.join(missing)}."
        return "Little or no auditable evidence was found for this criterion."

    def _structured_output_strings(self, solution: SolutionPackage) -> list[str]:
        strings: list[str] = []
        for text in solution.results:
            if self.FILE_PATTERN.search(text):
                strings.append(text)
        for evidence in solution.evidence_map:
            if self.FILE_PATTERN.search(evidence.evidence_text) or self.FILE_PATTERN.search(evidence.source_section):
                strings.append(evidence.evidence_text or evidence.source_section)
        return strings

    @staticmethod
    def _has_coordinate_unit_signal(solution: SolutionPackage) -> bool:
        haystack = " ".join(
            solution.problem_understanding.assumptions
            + solution.problem_understanding.constraints
            + solution.formalization.constraints
            + ([solution.validation.details] if solution.validation.details else [])
        ).lower()
        keywords = ["coordinate", "origin", "x", "y", "z", "meter", "meters", "m/s", "seconds", "unit", "altitude", "height"]
        return any(keyword in haystack for keyword in keywords)

    @staticmethod
    def _has_problem_specific_signal(solution: SolutionPackage) -> bool:
        haystack = " ".join(
            solution.problem_understanding.objectives
            + solution.problem_understanding.constraints
            + solution.problem_understanding.assumptions
            + solution.modeling_plan.chosen_subproblems
            + solution.formalization.constraints
            + solution.results
            + ([solution.summary.main_approach] if solution.summary.main_approach else [])
        ).lower()
        keywords = ["fy1", "fy2", "fy3", "m1", "m2", "m3", "smoke", "occlusion", "missile", "uav", "result1.xlsx", "result2.xlsx", "result3.xlsx"]
        return sum(1 for keyword in keywords if keyword in haystack) >= 3

    @staticmethod
    def _has_branch_alignment_signal(solution: SolutionPackage) -> bool:
        haystack = " ".join(
            solution.summary.method_tags
            + solution.summary.claimed_strengths
            + ([solution.summary.main_approach] if solution.summary.main_approach else [])
            + ([solution.method.family] if solution.method.family else [])
            + ([solution.method.algorithm] if solution.method.algorithm else [])
        ).lower()
        keywords = ["geometry", "physics", "decomposition", "heuristic", "robust", "shared", "reuse", "kernel", "layer"]
        return any(keyword in haystack for keyword in keywords)

    @staticmethod
    def _has_sensitivity_signal(solution: SolutionPackage) -> bool:
        haystack = " ".join(
            solution.validation.types
            + solution.interpretation.future_improvements
            + solution.interpretation.limitations
            + ([solution.validation.details] if solution.validation.details else [])
        ).lower()
        keywords = ["sensitivity", "restart", "seed", "convergence", "robust", "time-step", "radius", "gravity", "g ", "sinking"]
        return any(keyword in haystack for keyword in keywords)

    @staticmethod
    def _has_feasibility_signal(solution: SolutionPackage) -> bool:
        haystack = " ".join(
            solution.problem_understanding.constraints
            + solution.formalization.constraints
            + ([solution.validation.details] if solution.validation.details else [])
            + solution.interpretation.limitations
        ).lower()
        keywords = ["70", "140", "interval", "detonation", "altitude", "feasible", "constraint", ">= 1", ">=0", "height"]
        return sum(1 for keyword in keywords if keyword in haystack) >= 2


class LLMBasedRubricScorer:
    def __init__(self, dotenv_path: str = ".env", system_prompt: str = DEFAULT_SCORING_SYSTEM_PROMPT):
        config = load_app_config(dotenv_path)
        self.client = OpenAICompatibleClient(config.llm)
        self.system_prompt = system_prompt

    def _score_all_criteria(self, rubric: Rubric, submission: SolutionSubmission, solution: SolutionPackage) -> dict:
        user_prompt = json.dumps(
            {
                "task": "Evaluate one mathematical-modeling submission against the full rubric in one pass.",
                "rubric_id": rubric.rubric_id,
                "submission_id": submission.submission_id,
                "rubric": rubric.model_dump(mode="json"),
                "solution_package": solution.model_dump(mode="json"),
                "required_output_schema": {
                    "criterion_results": [
                        {
                            "criterion_id": "string",
                            "score": "integer",
                            "matched_evidence": ["string"],
                            "missing_evidence": ["string"],
                            "uncertainty": "low|medium|high",
                            "comment": "string",
                        }
                    ],
                    "global_flags": ["string"],
                },
                "instructions": [
                    "Return one result for every criterion in the rubric.",
                    "Judge each criterion independently using its own anchors and required_evidence.",
                    "Use acceptable variants to avoid method-specific bias.",
                    "Do not reward polished wording without evidence.",
                    "Keep matched_evidence and missing_evidence concrete and concise.",
                    "If evidence is ambiguous, reflect that in uncertainty rather than inventing evidence.",
                    "Do not omit any criterion.",
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
        return self.client.chat_json(self.system_prompt, user_prompt)

    @staticmethod
    def _coerce_str_list(value) -> list[str]:
        if isinstance(value, list):
            return [str(item) for item in value]
        return [str(value)] if value else []

    @staticmethod
    def _coerce_uncertainty(value: str) -> str:
        if value in {"low", "medium", "high"}:
            return value
        return "medium"

    @staticmethod
    def _coerce_score(value, anchors: dict[str, str]) -> int:
        try:
            score = int(value)
        except (TypeError, ValueError):
            score = 0
        if anchors:
            valid_scores = sorted(int(key) for key in anchors.keys())
            if score < valid_scores[0]:
                return valid_scores[0]
            if score > valid_scores[-1]:
                return valid_scores[-1]
        return score

    def score(self, rubric: Rubric, submission: SolutionSubmission, solution: SolutionPackage) -> EvaluationRecord:
        response = self._score_all_criteria(rubric, submission, solution)
        result_map = {
            str(item.get("criterion_id")): item
            for item in response.get("criterion_results", [])
            if isinstance(item, dict) and item.get("criterion_id")
        }
        criterion_results: list[CriterionResult] = []
        dimension_scores: dict[str, float] = {}
        global_flags: list[str] = []
        total = 0.0

        for dimension in rubric.dimensions:
            dim_score = 0.0
            for criterion in dimension.criteria:
                payload = result_map.get(criterion.criterion_id, {})
                result = CriterionResult(
                    criterion_id=criterion.criterion_id,
                    score=self._coerce_score(payload.get("score", 0), criterion.score_anchors),
                    matched_evidence=self._coerce_str_list(payload.get("matched_evidence", [])),
                    missing_evidence=self._coerce_str_list(payload.get("missing_evidence", criterion.required_evidence)),
                    uncertainty=self._coerce_uncertainty(payload.get("uncertainty", "high" if not payload else "medium")),
                    comment=str(payload.get("comment", "")).strip() or None,
                )
                criterion_results.append(result)
                dim_score += result.score
            dimension_scores[dimension.dimension_id] = dim_score
            total += dim_score

        if any(item.uncertainty == "high" for item in criterion_results):
            global_flags.append("high_uncertainty_present")
        global_flags.extend(self._coerce_str_list(response.get("global_flags", [])))
        global_flags.append("single_pass_scoring")

        return EvaluationRecord(
            evaluation_id=f"eval_{submission.submission_id}_{rubric.rubric_id}",
            submission_id=submission.submission_id,
            solution_id=solution.solution_id,
            problem_id=submission.problem_id,
            rubric_id=rubric.rubric_id,
            total_score=total,
            dimension_scores=dimension_scores,
            criterion_results=criterion_results,
            global_flags=global_flags,
        )


class AutoRubricScorer:
    def __init__(self, dotenv_path: str = ".env"):
        self.dotenv_path = dotenv_path
        self.baseline = BaselineRubricScorer()
        self.heuristic = HeuristicRubricScorer()

    def score(self, rubric: Rubric, submission: SolutionSubmission, solution: SolutionPackage) -> EvaluationRecord:
        if os.environ.get("RUBRIC_USE_LLM_SCORER", "").strip().lower() not in {"1", "true", "yes"}:
            return self.heuristic.score(rubric, submission, solution)
        try:
            scorer = LLMBasedRubricScorer(self.dotenv_path)
            return scorer.score(rubric, submission, solution)
        except LLMClientError:
            return self.heuristic.score(rubric, submission, solution)
