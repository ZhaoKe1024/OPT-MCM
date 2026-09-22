from __future__ import annotations

import argparse
import json

from rubric_workflow.workflow.single_pass_iterative import run_single_pass_iteration


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--problem-analysis", required=True)
    parser.add_argument("--rubric", required=True)
    parser.add_argument("--solution-report", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--problem-id", default="高教社杯2025A")
    parser.add_argument("--branch-id", default="branch_02_decomposition_optimization")
    parser.add_argument("--branch-family", default="decomposition_optimization")
    parser.add_argument("--dotenv-path", default=".env")
    parser.add_argument("--write-raw-response", action="store_true")
    args = parser.parse_args()

    manifest = run_single_pass_iteration(
        problem_analysis_path=args.problem_analysis,
        rubric_path=args.rubric,
        solution_report_path=args.solution_report,
        output_dir=args.output_dir,
        branch_id=args.branch_id,
        branch_family=args.branch_family,
        problem_id=args.problem_id,
        dotenv_path=args.dotenv_path,
        write_raw_response=args.write_raw_response,
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
