from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from rubric_workflow.schemas import IterativeRunArtifact, ProblemSpec, RoundSummary, Rubric, SolutionSubmission
from rubric_workflow.services.handoff import RevisionHandoffService
from rubric_workflow.services.io import read_json, write_json
from rubric_workflow.services.store import LocalJSONStore
from rubric_workflow.workflow.round import run_iteration_round


def run_iterative(
    problem_path: str = "examples/problem.json",
    rubric_path: str = "examples/rubric.json",
    submissions_path: str = "examples/submissions.json",
    output_root: str = "runs/iterative_demo_run",
    max_rounds: int = 3,
    handoff_mode: str = "load_if_available",
    revision_input_root: str | None = None,
) -> dict:
    output_path = Path(output_root)
    if output_path.exists():
        shutil.rmtree(output_path)

    problem = ProblemSpec.model_validate(read_json(problem_path))
    current_rubric = Rubric.model_validate(read_json(rubric_path))
    submissions = [SolutionSubmission.model_validate(item) for item in read_json(submissions_path)]

    store = LocalJSONStore(output_root)
    handoff = RevisionHandoffService()
    round_summaries: list[RoundSummary] = []
    stop_reason = "max_rounds_reached"

    for round_index in range(1, max_rounds + 1):
        round_root = Path(output_root) / f"round_{round_index:02d}"
        if revision_input_root:
            next_submissions_path = Path(revision_input_root) / f"round_{round_index + 1:02d}_submissions.json"
        else:
            next_submissions_path = Path(output_root) / f"round_{round_index + 1:02d}" / "incoming" / "submissions.json"
        summary, artifact = run_iteration_round(
            problem,
            current_rubric,
            submissions,
            str(round_root),
            round_index=round_index,
            expected_next_submissions_path=str(next_submissions_path),
        )

        next_rubric = artifact.fusion.fused_rubric if artifact.fusion is not None else current_rubric
        next_submissions = submissions
        revised = handoff.load_revised_submissions(next_submissions_path)
        if handoff_mode == "stop":
            stop_reason = "awaiting_external_revisions"
        elif handoff_mode == "load_if_available" and revised is not None:
            next_submissions = revised
        elif handoff_mode == "reuse":
            next_submissions = submissions

        round_summaries.append(
            RoundSummary(
                round_index=round_index,
                input_rubric_id=current_rubric.rubric_id,
                output_rubric_id=next_rubric.rubric_id,
                input_submission_count=len(submissions),
                output_submission_count=len(next_submissions),
                counterexamples=summary["counterexamples"],
                accepted_proposals=summary["accepted_proposals"],
                rejected_proposals=summary["rejected_proposals"],
                fused=next_rubric.rubric_id != current_rubric.rubric_id,
            )
        )

        current_rubric = next_rubric
        submissions = next_submissions

        if handoff_mode == "stop":
            break

        if next_rubric.rubric_id == round_summaries[-1].input_rubric_id:
            stop_reason = "no_substantive_rubric_change"
            break

        if summary["accepted_proposals"] == 0:
            stop_reason = "no_accepted_proposals"
            break

    run_artifact = IterativeRunArtifact(
        run_id=Path(output_root).name,
        problem_id=problem.problem_id,
        initial_rubric_id=Rubric.model_validate(read_json(rubric_path)).rubric_id,
        final_rubric_id=current_rubric.rubric_id,
        total_rounds=len(round_summaries),
        round_summaries=round_summaries,
        stop_reason=stop_reason,
        notes=[
            f"Iterative runner handoff_mode={handoff_mode}.",
            "External solver can revise submissions between rounds via exported revision_handoff bundles.",
        ],
    )

    store.save_model("run_history/iterative_run_artifact.json", run_artifact)
    store.save_model("run_history/final_rubric.json", current_rubric)

    final_summary = {
        "run_id": Path(output_root).name,
        "problem_id": problem.problem_id,
        "initial_rubric_id": run_artifact.initial_rubric_id,
        "final_rubric_id": run_artifact.final_rubric_id,
        "total_rounds": run_artifact.total_rounds,
        "stop_reason": run_artifact.stop_reason,
    }
    write_json(Path(output_root) / "run_history" / "summary.json", final_summary)
    return final_summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--problem", default="examples/problem.json")
    parser.add_argument("--rubric", default="examples/rubric.json")
    parser.add_argument("--submissions", default="examples/submissions.json")
    parser.add_argument("--output-root", default="runs/iterative_demo_run")
    parser.add_argument("--max-rounds", type=int, default=3)
    parser.add_argument("--handoff-mode", choices=["reuse", "load_if_available", "stop"], default="load_if_available")
    parser.add_argument("--revision-input-root", default=None)
    args = parser.parse_args()

    summary = run_iterative(
        problem_path=args.problem,
        rubric_path=args.rubric,
        submissions_path=args.submissions,
        output_root=args.output_root,
        max_rounds=args.max_rounds,
        handoff_mode=args.handoff_mode,
        revision_input_root=args.revision_input_root,
    )
    print(summary)


if __name__ == "__main__":
    main()
