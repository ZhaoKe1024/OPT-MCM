from __future__ import annotations

import argparse
from pathlib import Path

from rubric_workflow.services.branch_rubric import build_branch_rubric_package


def default_problem_analysis(prompts_dir: str | Path) -> Path:
    prompts_path = Path(prompts_dir).resolve()
    return Path("runs") / "problem_analysis_prompts" / prompts_path.parent.name / "problem_analysis.md"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--prompts-dir", required=True)
    parser.add_argument("--problem-analysis", default=None)
    parser.add_argument("--output-root", default=None)
    parser.add_argument("--dotenv-path", default=".env")
    args = parser.parse_args()

    problem_analysis = args.problem_analysis or str(default_problem_analysis(args.prompts_dir))
    summary = build_branch_rubric_package(
        prompts_dir=args.prompts_dir,
        problem_analysis_path=problem_analysis,
        output_root=args.output_root,
        dotenv_path=args.dotenv_path,
    )
    print(summary)


if __name__ == "__main__":
    main()
