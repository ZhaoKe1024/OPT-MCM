from __future__ import annotations

import argparse
from pathlib import Path

from rubric_workflow.schemas import ProblemSpec, Rubric, SolutionSubmission, SubTask
from rubric_workflow.services.io import read_json, write_json
from rubric_workflow.workflow.round import run_iteration_round


def _load_submission_list(path: Path) -> list[SolutionSubmission]:
    payload = read_json(path)
    if isinstance(payload, dict):
        payload = [payload]
    return [SolutionSubmission.model_validate(item) for item in payload]


def _candidate_submission_paths(branch_output_dir: Path) -> list[Path]:
    return [
        branch_output_dir / "submission.json",
        branch_output_dir / "final_submission.json",
        branch_output_dir / "results" / "submission_final.json",
    ]


def _find_submission_path(branch_output_dir: Path) -> Path:
    for candidate in _candidate_submission_paths(branch_output_dir):
        if not candidate.exists():
            continue
        try:
            _load_submission_list(candidate)
            return candidate
        except Exception:
            continue
    raise FileNotFoundError(f"No submission file found under {branch_output_dir}")


def _build_problem_spec(problem_id: str, title: str, raw_text: str) -> ProblemSpec:
    return ProblemSpec(
        problem_id=problem_id,
        title=title,
        raw_text=raw_text,
        subtasks=[
            SubTask(subtask_id="P1", description="Compute fixed-parameter occlusion duration for FY1 versus M1.", task_type="calculation"),
            SubTask(subtask_id="P2", description="Optimize FY1 single-bomb strategy against M1.", task_type="optimization"),
            SubTask(subtask_id="P3", description="Optimize FY1 three-bomb strategy against M1.", task_type="optimization"),
            SubTask(subtask_id="P4", description="Optimize FY1/FY2/FY3 one-bomb-each strategy against M1.", task_type="optimization"),
            SubTask(subtask_id="P5", description="Optimize five-UAV multi-bomb strategy against M1/M2/M3.", task_type="optimization"),
        ],
        constraints=[
            "UAV speed 70-140 m/s, constant altitude, straight-line flight after choosing direction.",
            "Missiles fly at 300 m/s toward the decoy origin.",
            "Smoke cloud effective radius 10 m, effective duration 20 s, sinking at 3 m/s after detonation.",
            "Same-UAV release interval at least 1 s.",
            "Bomb follows projectile motion after release; horizontal velocity inherited from UAV.",
        ],
        deliverables=[
            "Structured solution submission in repository protocol format.",
            "Question-wise results for P1-P5.",
            "Template-aligned output artifacts where required by the problem.",
            "Validation or limitation evidence supporting the reported strategy.",
        ],
        obligations=[
            "Identify objectives, constraints, assumptions, and deliverables correctly.",
            "Provide an executable model or decision mechanism tied to the problem.",
            "Present branch-aligned evidence rather than only algorithm names.",
            "Report results and artifacts in a usable structured form.",
            "Include feasibility, validation, sensitivity, or explicit limitation evidence.",
        ],
    )


def _load_or_create_problem(problem_dir: Path, root_dir: Path) -> tuple[ProblemSpec, Path]:
    problem_json_path = root_dir / "problem.json"
    if problem_json_path.exists():
        return ProblemSpec.model_validate(read_json(problem_json_path)), problem_json_path

    title = problem_dir.name
    raw_text = (problem_dir / "A题.md").read_text(encoding="utf-8")
    problem = _build_problem_spec(problem_id=title, title=title, raw_text=raw_text)
    write_json(problem_json_path, problem.model_dump(mode="json"))
    return problem, problem_json_path


def run_branch_iterations(
    *,
    root_dir: str | Path,
    problem_dir: str | Path,
    branch_ids: list[str] | None = None,
    output_root: str | Path | None = None,
) -> dict:
    root = Path(root_dir).resolve()
    problem_path = Path(problem_dir).resolve()
    run_root = Path(output_root).resolve() if output_root else root / "rubric_iterations"
    rubrics_dir = root / "rubrics"

    problem, problem_json_path = _load_or_create_problem(problem_path, root)
    selected_branch_ids = branch_ids or [
        "branch_01_geometry_first",
        "branch_02_decomposition_optimization",
        "branch_03_global_search_heuristic",
        "branch_04_multiobjective_robust",
    ]

    run_root.mkdir(parents=True, exist_ok=True)
    summaries: list[dict] = []

    for branch_id in selected_branch_ids:
        rubric_path = rubrics_dir / f"{branch_id}.json"
        if not rubric_path.exists():
            raise FileNotFoundError(f"Rubric not found: {rubric_path}")

        branch_output_dir = root / f"output_{branch_id}"
        submission_path = _find_submission_path(branch_output_dir)

        rubric = Rubric.model_validate(read_json(rubric_path))
        submissions = _load_submission_list(submission_path)

        round_output = run_root / branch_id / "round_01"
        summary, _artifact = run_iteration_round(
            problem=problem,
            rubric=rubric,
            submissions=submissions,
            output_root=str(round_output),
            round_index=1,
            expected_next_submissions_path=str(run_root / branch_id / "round_02" / "incoming" / "submissions.json"),
        )
        summaries.append(
            {
                "branch_id": branch_id,
                "rubric_path": str(rubric_path),
                "submission_path": str(submission_path),
                "problem_json_path": str(problem_json_path),
                "round_output": str(round_output),
                "summary": summary,
            }
        )

    manifest = {
        "root_dir": str(root),
        "problem_dir": str(problem_path),
        "problem_json_path": str(problem_json_path),
        "output_root": str(run_root),
        "branches": summaries,
    }
    write_json(run_root / "manifest.json", manifest)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root-dir", required=True)
    parser.add_argument("--problem-dir", required=True)
    parser.add_argument("--output-root", default=None)
    parser.add_argument("--branches", nargs="*", default=None)
    args = parser.parse_args()

    summary = run_branch_iterations(
        root_dir=args.root_dir,
        problem_dir=args.problem_dir,
        branch_ids=args.branches,
        output_root=args.output_root,
    )
    print(summary)


if __name__ == "__main__":
    main()
