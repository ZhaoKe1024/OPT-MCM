from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

from rubric_workflow.services.io import write_json
from rubric_workflow.workflow.single_pass_core import (
    load_single_pass_context,
    run_single_pass_context,
    write_single_pass_outputs,
)


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _snapshot_file(path: str | Path) -> dict:
    file_path = Path(path).resolve()
    text = file_path.read_text(encoding="utf-8")
    return {
        "path": str(file_path),
        "size": file_path.stat().st_size,
        "sha256": _sha256_text(text),
    }


def _round_dir(root: Path, round_index: int) -> Path:
    return root / f"round_{round_index:02d}"


def run_single_pass_iteration(
    *,
    problem_analysis_path: str | Path,
    rubric_path: str | Path,
    solution_report_path: str | Path,
    output_dir: str | Path,
    branch_id: str,
    branch_family: str,
    problem_id: str | None = None,
    dotenv_path: str | Path = ".env",
    write_raw_response: bool = False,
) -> dict:
    context = load_single_pass_context(
        problem_analysis_path=problem_analysis_path,
        rubric_path=rubric_path,
        solution_report_path=solution_report_path,
        branch_id=branch_id,
        branch_family=branch_family,
        problem_id=problem_id,
        report_target_name=Path(solution_report_path).name,
    )
    result = run_single_pass_context(context=context, dotenv_path=dotenv_path)
    manifest = {
        "problem_id": problem_id,
        "branch_id": branch_id,
        "branch_family": branch_family,
        "problem_analysis": _snapshot_file(problem_analysis_path),
        "input_rubric": _snapshot_file(rubric_path),
        "solution_report": _snapshot_file(solution_report_path),
        "files": ["refined_rubric.json", "evaluation.md", "feedback.md"] + (["response.json"] if write_raw_response else []),
        "write_raw_response": write_raw_response,
    }
    write_single_pass_outputs(output_dir, result, manifest)
    return {
        "output_dir": str(Path(output_dir).resolve()),
        "refined_rubric_path": str((Path(output_dir) / "refined_rubric.json").resolve()),
        "evaluation_path": str((Path(output_dir) / "evaluation.md").resolve()),
        "feedback_path": str((Path(output_dir) / "feedback.md").resolve()),
        "manifest_path": str((Path(output_dir) / "manifest.json").resolve()),
    }


def run_single_pass_iterations(
    *,
    problem_analysis_path: str | Path,
    initial_rubric_path: str | Path,
    solution_report_path: str | Path,
    output_root: str | Path,
    branch_id: str,
    branch_family: str,
    problem_id: str | None = None,
    max_rounds: int = 1,
    clean_output: bool = False,
    dotenv_path: str | Path = ".env",
    write_raw_response: bool = False,
) -> dict:
    run_root = Path(output_root).resolve()
    if clean_output and run_root.exists():
        shutil.rmtree(run_root)
    run_root.mkdir(parents=True, exist_ok=True)

    current_rubric_path = Path(initial_rubric_path).resolve()
    rounds: list[dict] = []

    for round_index in range(1, max_rounds + 1):
        round_root = _round_dir(run_root, round_index)
        iteration_result = run_single_pass_iteration(
            problem_analysis_path=problem_analysis_path,
            rubric_path=current_rubric_path,
            solution_report_path=solution_report_path,
            output_dir=round_root / "artifacts",
            branch_id=branch_id,
            branch_family=branch_family,
            problem_id=problem_id,
            dotenv_path=dotenv_path,
            write_raw_response=write_raw_response,
        )
        round_summary = {
            "round_index": round_index,
            "input_rubric_path": str(current_rubric_path),
            **iteration_result,
        }
        write_json(round_root / "round_summary.json", round_summary)
        rounds.append(round_summary)
        current_rubric_path = Path(iteration_result["refined_rubric_path"])

    final_root = run_root / "final"
    final_root.mkdir(parents=True, exist_ok=True)
    if rounds:
        last_artifacts = Path(rounds[-1]["output_dir"])
        for name in ["refined_rubric.json", "evaluation.md", "feedback.md", "response.json", "manifest.json"]:
            source = last_artifacts / name
            if source.exists():
                shutil.copy2(source, final_root / name)

    run_manifest = {
        "problem_id": problem_id,
        "branch_id": branch_id,
        "branch_family": branch_family,
        "problem_analysis_path": str(Path(problem_analysis_path).resolve()),
        "initial_rubric_path": str(Path(initial_rubric_path).resolve()),
        "solution_report_path": str(Path(solution_report_path).resolve()),
        "output_root": str(run_root),
        "max_rounds": max_rounds,
        "rounds": rounds,
        "final_rubric_path": str((final_root / "refined_rubric.json").resolve()) if rounds else None,
        "final_evaluation_path": str((final_root / "evaluation.md").resolve()) if rounds else None,
        "final_feedback_path": str((final_root / "feedback.md").resolve()) if rounds else None,
        "write_raw_response": write_raw_response,
    }
    write_json(run_root / "run_manifest.json", run_manifest)
    return run_manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--problem-analysis", required=True)
    parser.add_argument("--rubric", required=True)
    parser.add_argument("--solution-report", required=True)
    parser.add_argument("--output-root", required=True)
    parser.add_argument("--branch-id", required=True)
    parser.add_argument("--branch-family", required=True)
    parser.add_argument("--problem-id", default=None)
    parser.add_argument("--max-rounds", type=int, default=1)
    parser.add_argument("--clean-output", action="store_true")
    parser.add_argument("--dotenv-path", default=".env")
    parser.add_argument("--write-raw-response", action="store_true")
    args = parser.parse_args()

    manifest = run_single_pass_iterations(
        problem_analysis_path=args.problem_analysis,
        initial_rubric_path=args.rubric,
        solution_report_path=args.solution_report,
        output_root=args.output_root,
        branch_id=args.branch_id,
        branch_family=args.branch_family,
        problem_id=args.problem_id,
        max_rounds=args.max_rounds,
        clean_output=args.clean_output,
        dotenv_path=args.dotenv_path,
        write_raw_response=args.write_raw_response,
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
