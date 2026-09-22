from __future__ import annotations

import json
import os

from rubric_workflow.schemas import CriterionFeedback, EvaluationRecord, SolutionPackage, SolverFeedback
from rubric_workflow.services.env import load_app_config
from rubric_workflow.services.llm_client import LLMClientError, OpenAICompatibleClient


DEFAULT_FEEDBACK_SYSTEM_PROMPT = """You generate solver-facing feedback for mathematical modeling submissions.
The solver is external to this repository.
Use the evaluation record to produce concrete revision guidance.
Do not simply restate scores.
Focus on missing evidence, reasoning gaps, validation weaknesses, and the highest-value fixes.
Return only valid JSON."""


class BaselineFeedbackGenerator:
    def generate(self, evaluation: EvaluationRecord, solution: SolutionPackage) -> SolverFeedback:
        criterion_feedback = [
            CriterionFeedback(
                criterion_id=item.criterion_id,
                score=item.score,
                strengths=[],
                weaknesses=["Criterion not yet fully evaluated because fallback feedback is in use."],
                missing_evidence=item.missing_evidence,
                actionable_suggestions=["Provide explicit evidence for the required rubric obligation."],
            )
            for item in evaluation.criterion_results
        ]
        return SolverFeedback(
            feedback_id=f"feedback_{evaluation.evaluation_id}",
            submission_id=evaluation.submission_id,
            problem_id=evaluation.problem_id,
            rubric_id=evaluation.rubric_id,
            total_score=evaluation.total_score,
            summary="Baseline fallback feedback artifact.",
            strengths=[],
            weaknesses=["LLM feedback generation is unavailable, so baseline feedback is being used."],
            priority_fixes=[
                "Add clearer structured evidence for each rubric criterion.",
                "Attach validation and limitations explicitly in the solution package.",
                "Align explicit evidence_map entries with the rubric obligations you intend to satisfy.",
            ],
            criterion_feedback=criterion_feedback,
            derived_from_evaluation_id=evaluation.evaluation_id,
        )


class LLMBasedFeedbackGenerator:
    def __init__(self, dotenv_path: str = ".env", system_prompt: str = DEFAULT_FEEDBACK_SYSTEM_PROMPT):
        config = load_app_config(dotenv_path)
        self.client = OpenAICompatibleClient(config.llm)
        self.system_prompt = system_prompt

    def generate(self, evaluation: EvaluationRecord, solution: SolutionPackage) -> SolverFeedback:
        user_prompt = json.dumps(
            {
                "task": "Generate solver-facing actionable feedback for one mathematical modeling submission.",
                "evaluation": evaluation.model_dump(mode="json"),
                "solution_package": solution.model_dump(mode="json"),
                "required_output_schema": {
                    "summary": "string",
                    "strengths": ["string"],
                    "weaknesses": ["string"],
                    "priority_fixes": ["string"],
                    "criterion_feedback": [
                        {
                            "criterion_id": "string",
                            "score": "integer",
                            "strengths": ["string"],
                            "weaknesses": ["string"],
                            "missing_evidence": ["string"],
                            "actionable_suggestions": ["string"],
                        }
                    ],
                },
                "instructions": [
                    "The feedback is for an external solver that will revise the submission.",
                    "Do not just repeat the evaluation record.",
                    "Use the solution package to make feedback specific to the current submission structure.",
                    "Prioritize changes that would most improve rubric coverage and evidence quality.",
                    "Keep each suggestion concrete and localized.",
                ],
            },
            ensure_ascii=False,
            indent=2,
        )
        response = self.client.chat_json(self.system_prompt, user_prompt)
        criterion_feedback = [
            CriterionFeedback.model_validate(item)
            for item in response.get("criterion_feedback", [])
        ]
        return SolverFeedback(
            feedback_id=f"feedback_{evaluation.evaluation_id}",
            submission_id=evaluation.submission_id,
            problem_id=evaluation.problem_id,
            rubric_id=evaluation.rubric_id,
            total_score=evaluation.total_score,
            summary=str(response.get("summary", "")),
            strengths=[str(item) for item in response.get("strengths", [])],
            weaknesses=[str(item) for item in response.get("weaknesses", [])],
            priority_fixes=[str(item) for item in response.get("priority_fixes", [])],
            criterion_feedback=criterion_feedback,
            derived_from_evaluation_id=evaluation.evaluation_id,
        )


class AutoFeedbackGenerator:
    def __init__(self, dotenv_path: str = ".env"):
        self.dotenv_path = dotenv_path
        self.baseline = BaselineFeedbackGenerator()

    def generate(self, evaluation: EvaluationRecord, solution: SolutionPackage) -> SolverFeedback:
        if os.environ.get("RUBRIC_USE_LLM_FEEDBACK", "").strip().lower() not in {"1", "true", "yes"}:
            return self.baseline.generate(evaluation, solution)
        try:
            generator = LLMBasedFeedbackGenerator(self.dotenv_path)
            return generator.generate(evaluation, solution)
        except LLMClientError:
            return self.baseline.generate(evaluation, solution)
