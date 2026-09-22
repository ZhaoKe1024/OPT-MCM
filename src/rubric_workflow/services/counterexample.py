from __future__ import annotations

from rubric_workflow.schemas import CounterexampleCase, EvaluationRecord, SolutionPackage, SolutionSubmission


class CounterexampleMiner:
    """
    Heuristic Phase-3 miner.

    It does not require a gold label, but it uses the structured solution
    package plus evaluation symptoms to surface likely mismatch cases that
    should drive rubric refinement.
    """

    def mine(
        self,
        submissions: list[SolutionSubmission],
        solutions: list[SolutionPackage],
        evaluations: list[EvaluationRecord],
    ) -> list[CounterexampleCase]:
        cases: list[CounterexampleCase] = []

        for index, (submission, solution, evaluation) in enumerate(zip(submissions, solutions, evaluations), start=1):
            cases.extend(self._mine_for_submission(index, submission, solution, evaluation))

        return cases

    def _mine_for_submission(
        self,
        start_index: int,
        submission: SolutionSubmission,
        solution: SolutionPackage,
        evaluation: EvaluationRecord,
    ) -> list[CounterexampleCase]:
        cases: list[CounterexampleCase] = []
        next_id = start_index * 10

        has_substantial_structure = any(
            [
                bool(solution.problem_understanding.objectives),
                bool(solution.problem_understanding.constraints),
                bool(solution.formalization.variables),
                bool(solution.formalization.objective),
                bool(solution.formalization.constraints),
                bool(solution.validation.performed),
                bool(solution.evidence_map),
            ]
        )

        if evaluation.total_score == 0.0 and has_substantial_structure:
            cases.append(
                CounterexampleCase(
                    case_id=f"case_{next_id:03d}",
                    type="good_but_undervalued",
                    submission_id=submission.submission_id,
                    solution_id=solution.solution_id,
                    rubric_id=evaluation.rubric_id,
                    symptom="Structured submission received very low total score despite substantial modeling content.",
                    suspected_cause="Rubric or scorer may be under-crediting acceptable variants or missing evidence alignment.",
                    evidence=[
                        f"method_tags={solution.summary.method_tags}",
                        f"validation_performed={solution.validation.performed}",
                        f"evidence_items={len(solution.evidence_map)}",
                    ],
                )
            )
            next_id += 1

        high_uncertainty_criteria = [item.criterion_id for item in evaluation.criterion_results if item.uncertainty == "high"]
        if high_uncertainty_criteria:
            cases.append(
                CounterexampleCase(
                    case_id=f"case_{next_id:03d}",
                    type="ambiguous_scoring",
                    submission_id=submission.submission_id,
                    solution_id=solution.solution_id,
                    rubric_id=evaluation.rubric_id,
                    symptom="One or more criteria were scored with high uncertainty.",
                    suspected_cause="Criterion wording or evidence requirements may be too coarse or underspecified.",
                    evidence=[f"high_uncertainty_criteria={high_uncertainty_criteria}"],
                )
            )
            next_id += 1

        overly_high_scores_without_validation = (
            evaluation.total_score > 0
            and not solution.validation.performed
            and not solution.interpretation.limitations
            and bool(solution.summary.main_approach)
        )
        if overly_high_scores_without_validation:
            cases.append(
                CounterexampleCase(
                    case_id=f"case_{next_id:03d}",
                    type="bad_but_overvalued",
                    submission_id=submission.submission_id,
                    solution_id=solution.solution_id,
                    rubric_id=evaluation.rubric_id,
                    symptom="Submission earned positive score without validation evidence or limitations discussion.",
                    suspected_cause="Rubric may be rewarding surface structure more than robustness obligations.",
                    evidence=[
                        f"total_score={evaluation.total_score}",
                        "validation_performed=False",
                        "limitations=[]",
                    ],
                )
            )

        return cases
