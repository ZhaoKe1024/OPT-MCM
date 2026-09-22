"""Unit tests for scripts/run_rubric_coevolve_api.py.

These tests mock all API calls and filesystem side effects are kept inside a
temporary directory. No real API calls are made.
"""

from __future__ import annotations

import json
import shutil
import sys
import unittest
from argparse import Namespace
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import run_rubric_coevolve_api as rc  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
UNIT_TMP = REPO_ROOT / "runs" / "_unit_test_tmp"


@contextmanager
def test_tmp():
    if UNIT_TMP.exists():
        shutil.rmtree(UNIT_TMP, ignore_errors=True)
    UNIT_TMP.mkdir(parents=True, exist_ok=True)
    try:
        yield UNIT_TMP
    finally:
        shutil.rmtree(UNIT_TMP, ignore_errors=True)


def make_api_args() -> Namespace:
    return Namespace(
        api_key="test-key",
        base_url="https://api.example.com",
        model="test-model",
        max_tokens=100,
        temperature=0.0,
    )


def make_state(branch_id: str, tmp: Path) -> rc.BranchState:
    root = tmp / branch_id
    root.mkdir(parents=True, exist_ok=True)
    return rc.BranchState(
        branch_id=branch_id,
        branch_family="test_family",
        prompt_file=root / "prompt.md",
        rubric_file=root / "rubric.json",
        branch_root=root,
        report_path=root / "solution_report.md",
        prompt_text="prompt",
        rubric={"rubric_id": f"{branch_id}_rubric"},
    )


class TestRunParallel(unittest.TestCase):
    def test_run_parallel_returns_results_in_order(self):
        samples = [(i,) for i in range(5)]

        def square(x):
            return x * x

        results = rc.run_parallel(samples, process_func=square, thread_num=3, desc="square")
        self.assertEqual(len(results), 5)
        self.assertEqual(results[0], 0)
        self.assertEqual(results[4], 16)

    def test_run_parallel_empty_tasks(self):
        self.assertEqual(rc.run_parallel([], process_func=lambda x: x, thread_num=3), {})

    def test_run_parallel_handles_failure_with_none(self):
        samples = [(i,) for i in range(3)]

        def fail_on_two(x):
            if x == 2:
                raise RuntimeError("boom")
            return x

        results = rc.run_parallel(samples, process_func=fail_on_two, thread_num=2, max_retries=1)
        self.assertEqual(results[0], 0)
        self.assertEqual(results[1], 1)
        self.assertIsNone(results[2])


class TestExecuteRoundParallel(unittest.TestCase):
    def test_all_active_states_are_processed_and_mapped_by_branch_id(self):
        with test_tmp() as tmp:
            tmp_path = Path(tmp)
            states = [make_state(f"branch_{i}", tmp_path) for i in range(3)]
            called = []

            def fake_process(spec, analysis, api_args):
                called.append(spec.branch_id)
                return rc.BranchRoundResult(
                    branch_id=spec.branch_id,
                    refined_rubric={"rubric_id": f"{spec.branch_id}_r"},
                    evaluation_md="eval",
                    feedback_md="feedback",
                    report_hash="abc",
                )

            results = rc.execute_round_parallel(
                round_index=1,
                states=states,
                problem_analysis_text="analysis",
                problem_id="P",
                api_args=make_api_args(),
                thread_num=3,
                process_func=fake_process,
            )
            self.assertEqual(sorted(called), ["branch_0", "branch_1", "branch_2"])
            self.assertEqual(set(results.keys()), {"branch_0", "branch_1", "branch_2"})
            for state in states:
                self.assertIsNotNone(results[state.branch_id])
                self.assertEqual(results[state.branch_id].refined_rubric["rubric_id"], f"{state.branch_id}_r")


class TestProcessBranchRound(unittest.TestCase):
    def test_process_branch_round_writes_artifacts_and_detects_unchanged_report(self):
        with test_tmp() as tmp:
            tmp_path = Path(tmp)
            state = make_state("b1", tmp_path)
            state.report_path.write_text("old report", encoding="utf-8")
            spec = rc.BranchRoundSpec(
                round_index=1,
                branch_id="b1",
                branch_family="test",
                prompt_text="prompt",
                rubric={"rubric_id": "r0"},
                branch_root=state.branch_root,
                report_path=state.report_path,
                problem_id="P",
            )

            with patch.object(rc, "run_solver_api", return_value="old report") as mock_solver, patch.object(
                rc,
                "run_single_pass_api",
                return_value={"refined_rubric": {"rubric_id": "r1"}, "evaluation_md": "eval", "feedback_md": "fb"},
            ):
                result = rc.process_branch_round(spec, "analysis", make_api_args())

            self.assertEqual(result.stop_reason, "unchanged_report")
            self.assertEqual(result.refined_rubric["rubric_id"], "r1")
            self.assertTrue((state.branch_root / "round_01" / "artifacts" / "refined_rubric.json").exists())
            self.assertTrue((state.branch_root / "round_01" / "artifacts" / "evaluation.md").exists())
            self.assertTrue((state.branch_root / "round_01" / "artifacts" / "feedback.md").exists())
            mock_solver.assert_called_once()

    def test_process_branch_round_first_generation_no_stop(self):
        with test_tmp() as tmp:
            tmp_path = Path(tmp)
            state = make_state("b1", tmp_path)
            spec = rc.BranchRoundSpec(1, "b1", "test", "prompt", {"rubric_id": "r0"}, state.branch_root, state.report_path, "P")

            def fake_solver(*, solver_prompt_text, problem_analysis_text, report_target, api_args):
                report_target.write_text("new report", encoding="utf-8")
                return "new report"

            with patch.object(rc, "run_solver_api", side_effect=fake_solver), patch.object(
                rc,
                "run_single_pass_api",
                return_value={"refined_rubric": {"rubric_id": "r1"}, "evaluation_md": "eval", "feedback_md": "fb"},
            ):
                result = rc.process_branch_round(spec, "analysis", make_api_args())
            self.assertIsNone(result.stop_reason)
            self.assertEqual(result.report_hash, rc._sha256_text("new report"))


class TestMainRoundsSequentialBranchesParallel(unittest.TestCase):
    def test_rounds_are_sequential_and_each_round_calls_all_active_branches(self):
        """两轮顺序执行，每轮内 3 个分支都被并行调度。"""
        with test_tmp() as tmp:
            tmp_path = Path(tmp)
            states = [make_state(f"branch_{i}", tmp_path) for i in range(3)]
            round_events: list[tuple[int, str]] = []

            def fake_process(spec, analysis, api_args):
                round_events.append((spec.round_index, spec.branch_id))
                return rc.BranchRoundResult(
                    branch_id=spec.branch_id,
                    refined_rubric={"rubric_id": f"{spec.branch_id}_r{spec.round_index}"},
                    evaluation_md="eval",
                    feedback_md="feedback",
                    report_hash="hash",
                )

            # round 1
            results_1 = rc.execute_round_parallel(
                round_index=1,
                states=states,
                problem_analysis_text="analysis",
                problem_id="P",
                api_args=make_api_args(),
                thread_num=3,
                process_func=fake_process,
            )
            round_1_branches = {b for _, b in round_events}
            self.assertEqual(round_1_branches, {"branch_0", "branch_1", "branch_2"})
            for state in states:
                state.rubric = results_1[state.branch_id].refined_rubric
                state.prompt_text = results_1[state.branch_id].feedback_md

            # round 2 必须等 round 1 全部结束后才开始
            results_2 = rc.execute_round_parallel(
                round_index=2,
                states=states,
                problem_analysis_text="analysis",
                problem_id="P",
                api_args=make_api_args(),
                thread_num=3,
                process_func=fake_process,
            )
            round_2_events = [e for e in round_events if e[0] == 2]
            self.assertEqual(len(round_2_events), 3)
            for state in states:
                self.assertEqual(results_2[state.branch_id].refined_rubric["rubric_id"], f"{state.branch_id}_r2")


if __name__ == "__main__":
    unittest.main()
