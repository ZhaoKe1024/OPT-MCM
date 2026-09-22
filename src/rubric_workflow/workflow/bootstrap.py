from __future__ import annotations

from pathlib import Path
import shutil

from rubric_workflow.schemas import ProblemSpec, Rubric, SolutionSubmission
from rubric_workflow.services.io import read_json, write_json
from rubric_workflow.workflow.round import run_iteration_round


def run_bootstrap(
    problem_path: str = "examples/problem.json",
    rubric_path: str = "examples/rubric.json",
    submissions_path: str = "examples/submissions.json",
    output_root: str = "runs/demo_run",
) -> dict:
    output_path = Path(output_root)
    if output_path.exists():
        shutil.rmtree(output_path)

    problem = ProblemSpec.model_validate(read_json(problem_path))
    rubric = Rubric.model_validate(read_json(rubric_path))
    submissions = [SolutionSubmission.model_validate(item) for item in read_json(submissions_path)]
    summary, _artifact = run_iteration_round(problem, rubric, submissions, output_root, round_index=1)
    write_json(Path(output_root) / "artifact" / "summary.json", summary)
    return summary


def main() -> None:
    summary = run_bootstrap()
    print(summary)


if __name__ == "__main__":
    main()
