from __future__ import annotations

from pathlib import Path

from rubric_workflow.schemas import IterationArtifact, ProblemSpec, Rubric, SolutionSubmission
from rubric_workflow.services.counterexample import CounterexampleMiner
from rubric_workflow.services.feedback import AutoFeedbackGenerator
from rubric_workflow.services.fusion import RubricFusionService
from rubric_workflow.services.guardrail import TruthfulnessGuardrail
from rubric_workflow.services.handoff import RevisionHandoffService
from rubric_workflow.services.io import write_json
from rubric_workflow.services.normalizer import SubmissionNormalizer
from rubric_workflow.services.refinement import AutoRubricRefiner
from rubric_workflow.services.regression import RefinementRegressionValidator
from rubric_workflow.services.scorer import AutoRubricScorer
from rubric_workflow.services.store import LocalJSONStore


def run_iteration_round(
    problem: ProblemSpec,
    rubric: Rubric,
    submissions: list[SolutionSubmission],
    output_root: str,
    round_index: int = 1,
    expected_next_submissions_path: str | None = None,
) -> tuple[dict, IterationArtifact]:
    store = LocalJSONStore(output_root)

    normalizer = SubmissionNormalizer()
    scorer = AutoRubricScorer()
    feedback_generator = AutoFeedbackGenerator()
    miner = CounterexampleMiner()
    refiner = AutoRubricRefiner()
    guardrail = TruthfulnessGuardrail()
    regression = RefinementRegressionValidator()
    fusion = RubricFusionService()
    handoff = RevisionHandoffService()

    normalized_solutions = [normalizer.normalize(submission) for submission in submissions]
    evaluations = [
        scorer.score(rubric, submission, solution)
        for submission, solution in zip(submissions, normalized_solutions)
    ]
    feedbacks = [
        feedback_generator.generate(evaluation, solution)
        for evaluation, solution in zip(evaluations, normalized_solutions)
    ]
    cases = miner.mine(submissions, normalized_solutions, evaluations)
    proposals = refiner.propose(
        rubric,
        cases,
        submissions,
        normalized_solutions,
        evaluations,
        feedbacks,
        round_index=round_index,
    )

    accepted: list = []
    rejected: list[dict] = []
    for proposal in proposals:
        ok, reasons = guardrail.validate(rubric, proposal)
        if ok:
            accepted.append(proposal)
        else:
            rejected.append({"proposal": proposal.model_dump(mode="json"), "reasons": reasons})

    regression_report = regression.assess(evaluations, accepted)
    fusion_artifact = fusion.fuse(rubric, accepted)
    handoff_bundle = handoff.build_bundle(
        round_index=round_index,
        problem_id=problem.problem_id,
        current_rubric=rubric,
        next_rubric=fusion_artifact.fused_rubric,
        submissions=submissions,
        feedbacks=feedbacks,
        expected_submissions_path=expected_next_submissions_path or str(Path(output_root) / "revision_handoff" / "next_submissions.json"),
    )

    artifact = IterationArtifact(
        run_id=Path(output_root).name,
        problem_id=problem.problem_id,
        rubric_id=rubric.rubric_id,
        submissions=submissions,
        evaluations=evaluations,
        feedbacks=feedbacks,
        counterexamples=cases,
        accepted_proposals=accepted,
        rejected_proposals=rejected,
        fusion=fusion_artifact,
        revision_handoff=handoff_bundle,
        notes=[
            "Round artifact with evaluation, refinement, and rubric fusion path.",
            "Solver side is external and decoupled from this repository.",
            f"Regression scaffold status: {regression_report['status']}.",
        ],
    )

    store.save_model("problem/problem.json", problem)
    store.save_model("rubric/input_rubric.json", rubric)
    for index, submission in enumerate(submissions, start=1):
        store.save_model(f"submissions/submission_{index:03d}.json", submission)
    for index, evaluation in enumerate(evaluations, start=1):
        store.save_model(f"evaluations/evaluation_{index:03d}.json", evaluation)
    for index, feedback in enumerate(feedbacks, start=1):
        store.save_model(f"feedback/feedback_{index:03d}.json", feedback)
    for index, case in enumerate(cases, start=1):
        store.save_model(f"counterexamples/case_{index:03d}.json", case)
    for index, proposal in enumerate(accepted, start=1):
        store.save_model(f"proposals/proposal_{index:03d}.json", proposal)
    store.save_model("fusion/fusion_artifact.json", fusion_artifact)
    store.save_model("fusion/fused_rubric.json", fusion_artifact.fused_rubric)
    handoff.write_bundle(handoff_bundle, output_root, submissions=submissions, feedbacks=feedbacks)
    store.save_model("artifact/iteration_artifact.json", artifact)

    summary = {
        "run_id": Path(output_root).name,
        "problem_id": problem.problem_id,
        "rubric_id": rubric.rubric_id,
        "submissions": len(submissions),
        "evaluations": len(evaluations),
        "feedbacks": len(feedbacks),
        "counterexamples": len(cases),
        "accepted_proposals": len(accepted),
        "rejected_proposals": len(rejected),
        "phase": "phase_4_fusion",
        "regression": regression_report,
        "fusion": {
            "canonicalized_proposals": len(fusion_artifact.canonicalized_proposals),
            "abstraction_lifts": len(fusion_artifact.abstraction_lifts),
            "fused_rubric_id": fusion_artifact.fused_rubric_id,
        },
        "revision_handoff": {
            "requests": len(handoff_bundle.requests),
            "expected_submissions_path": handoff_bundle.expected_submissions_path,
        },
    }
    write_json(Path(output_root) / "artifact" / "summary.json", summary)
    return summary, artifact
