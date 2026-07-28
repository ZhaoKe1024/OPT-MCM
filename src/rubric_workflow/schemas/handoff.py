from __future__ import annotations

from pathlib import Path

from rubric_workflow.schemas import RevisionHandoffBundle, RevisionRequest, Rubric, SolutionSubmission, SolverFeedback
from rubric_workflow.services.io import read_json, write_json


class RevisionHandoffService:
    def build_bundle(
        self,
        round_index: int,
        problem_id: str,
        current_rubric: Rubric,
        next_rubric: Rubric,
        submissions: list[SolutionSubmission],
        feedbacks: list[SolverFeedback],
        expected_submissions_path: str,
    ) -> RevisionHandoffBundle:
        feedback_by_submission = {feedback.submission_id: feedback for feedback in feedbacks}
        requests: list[RevisionRequest] = []
        for submission in submissions:
            feedback = feedback_by_submission[submission.submission_id]
            next_submission_id = f"{submission.submission_id}_r{round_index + 1:02d}"
            requests.append(
                RevisionRequest(
                    request_id=f"revision_request_{round_index:02d}_{submission.submission_id}",
                    round_index=round_index,
                    submission_id=submission.submission_id,
                    problem_id=problem_id,
                    current_solution_id=submission.solution_package.solution_id,
                    feedback_id=feedback.feedback_id,
                    priority_fixes=feedback.priority_fixes,
                    expected_next_submission_id=next_submission_id,
                    expected_revision_of=submission.submission_id,
                )
            )

        return RevisionHandoffBundle(
            bundle_id=f"revision_handoff_round_{round_index:02d}",
            round_index=round_index,
            problem_id=problem_id,
            source_rubric_id=current_rubric.rubric_id,
            next_rubric_id=next_rubric.rubric_id,
            requests=requests,
            expected_submissions_path=expected_submissions_path,
            notes=[
                "External solver should create a SolutionSubmission list at expected_submissions_path.",
                "Each revised submission should set revision_of and consumed_feedback_ids.",
            ],
        )

    def write_bundle(
        self,
        bundle: RevisionHandoffBundle,
        output_root: str | Path,
        submissions: list[SolutionSubmission] | None = None,
        feedbacks: list[SolverFeedback] | None = None,
    ) -> None:
        root = Path(output_root)
        write_json(root / "revision_handoff" / "revision_handoff_bundle.json", bundle.model_dump(mode="json"))
        template = [
            {
                "submission_id": request.expected_next_submission_id,
                "problem_id": request.problem_id,
                "solver_metadata": {
                    "solver_name": None,
                    "solver_version": None,
                    "run_id": f"round_{request.round_index + 1:02d}",
                    "tags": ["revised"],
                },
                "revision_of": request.expected_revision_of,
                "consumed_feedback_ids": [request.feedback_id],
                "solution_package": {
                    "solution_id": f"solution_for_{request.expected_next_submission_id}",
                    "summary": {
                        "main_approach": None,
                        "method_tags": [],
                        "claimed_strengths": [],
                        "self_reported_weaknesses": [],
                    },
                    "problem_understanding": {
                        "objectives": [],
                        "constraints": [],
                        "assumptions": [],
                    },
                    "modeling_plan": {
                        "chosen_subproblems": [],
                        "rationale": None,
                        "alternatives_considered": [],
                    },
                    "formalization": {
                        "variables": [],
                        "objective": None,
                        "constraints": [],
                    },
                    "method": {
                        "family": None,
                        "algorithm": None,
                        "rationale": None,
                    },
                    "results": [],
                    "validation": {
                        "performed": False,
                        "types": [],
                        "details": None,
                    },
                    "interpretation": {
                        "practical_implications": [],
                        "limitations": [],
                        "future_improvements": [],
                    },
                    "evidence_map": [],
                },
            }
            for request in bundle.requests
        ]
        write_json(root / "revision_handoff" / "next_submissions_template.json", template)
        self._write_prompt_files(root / "revision_handoff", bundle, submissions or [], feedbacks or [])

    def load_revised_submissions(self, path: str | Path) -> list[SolutionSubmission] | None:
        revisions_path = Path(path)
        if not revisions_path.exists():
            return None
        return [SolutionSubmission.model_validate(item) for item in read_json(revisions_path)]

    def _write_prompt_files(
        self,
        handoff_dir: Path,
        bundle: RevisionHandoffBundle,
        submissions: list[SolutionSubmission],
        feedbacks: list[SolverFeedback],
    ) -> None:
        submission_by_id = {submission.submission_id: submission for submission in submissions}
        feedback_by_submission = {feedback.submission_id: feedback for feedback in feedbacks}

        aggregate_blocks: list[str] = [
            f"# Revision Prompts Round {bundle.round_index:02d}",
            "",
            f"- `problem_id`: `{bundle.problem_id}`",
            f"- `source_rubric_id`: `{bundle.source_rubric_id}`",
            f"- `next_rubric_id`: `{bundle.next_rubric_id}`",
            "",
            "下面每一段都可以直接复制给结果生成器。",
            "",
        ]

        for request in bundle.requests:
            submission = submission_by_id.get(request.submission_id)
            feedback = feedback_by_submission.get(request.submission_id)
            prompt_text = self._render_revision_prompt(bundle, request, submission, feedback)
            prompt_path = handoff_dir / f"{request.expected_next_submission_id}_prompt.md"
            prompt_path.write_text(prompt_text, encoding="utf-8")

            aggregate_blocks.extend(
                [
                    f"## {request.expected_next_submission_id}",
                    "",
                    prompt_text.strip(),
                    "",
                ]
            )

        (handoff_dir / "revision_prompts.md").write_text("\n".join(aggregate_blocks).strip() + "\n", encoding="utf-8")

    def _render_revision_prompt(
        self,
        bundle: RevisionHandoffBundle,
        request: RevisionRequest,
        submission: SolutionSubmission | None,
        feedback: SolverFeedback | None,
    ) -> str:
        current_solution_id = request.current_solution_id
        main_approach = submission.solution_package.summary.main_approach if submission is not None else None
        strengths = feedback.strengths if feedback is not None else []
        weaknesses = feedback.weaknesses if feedback is not None else []
        priority_fixes = feedback.priority_fixes if feedback is not None else request.priority_fixes
        criterion_feedback = feedback.criterion_feedback if feedback is not None else []

        lines = [
            "你现在要基于上一轮结果继续修订同一个解答，不要推翻重写，不要改变解法方向，重点是补证据、补交付物、补验证。",
            "",
            "本次修订目标：",
            f"- 原 submission_id: `{request.submission_id}`",
            f"- 新 submission_id: `{request.expected_next_submission_id}`",
            f"- `revision_of` 必须填写为 `{request.expected_revision_of}`",
            f"- `consumed_feedback_ids` 必须包含 `{request.feedback_id}`",
            f"- 输出仍然必须是协议格式 `SolutionSubmission` 列表 JSON",
            "",
        ]

        if main_approach:
            lines.extend(
                [
                    "当前方案主线：",
                    f"- {main_approach}",
                    "",
                ]
            )

        if strengths:
            lines.append("需要保留的已有优点：")
            lines.extend(f"- {item}" for item in strengths[:5])
            lines.append("")

        if weaknesses:
            lines.append("本轮主要问题：")
            lines.extend(f"- {item}" for item in weaknesses[:5])
            lines.append("")

        if priority_fixes:
            lines.append("必须优先完成的修改：")
            lines.extend(f"- {item}" for item in priority_fixes[:6])
            lines.append("")

        if criterion_feedback:
            lines.append("按 rubric 维度给出的定向修改意见：")
            for item in criterion_feedback:
                if not item.missing_evidence and not item.actionable_suggestions:
                    continue
                lines.append(f"- `{item.criterion_id}` 当前分数 {item.score}")
                if item.missing_evidence:
                    lines.append(f"  缺失证据: {'; '.join(item.missing_evidence[:3])}")
                if item.actionable_suggestions:
                    lines.append(f"  修改建议: {'; '.join(item.actionable_suggestions[:3])}")
            lines.append("")

        lines.extend(
            [
                "输出要求：",
                "- 只输出修订后的 `SolutionSubmission` 列表 JSON，不要输出解释性闲聊。",
                "- 保留原有有效内容，只修改必要字段。",
                "- 如果补充了结果文件、模板符合性、敏感性分析、验证说明，请明确写入 `results`、`validation`、`interpretation`、`evidence_map`。",
                "- 如果某个问题无法补齐，不要编造，改为在 `limitations` 中明确说明。",
                "",
                "本轮 rubric 上下文：",
                f"- 当前 rubric: `{bundle.source_rubric_id}`",
                f"- 下一轮会基于 `{bundle.next_rubric_id}` 继续评估",
                f"- 目标输出路径: `{bundle.expected_submissions_path}`",
            ]
        )
        return "\n".join(lines).strip() + "\n"
