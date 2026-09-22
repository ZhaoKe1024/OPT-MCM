from __future__ import annotations

import argparse
import os
import re
from pathlib import Path

from rubric_workflow.schemas import (
    CounterexampleCase,
    ProblemSpec,
    Rubric,
    SolutionPackage,
    SolutionSubmission,
    SolverMetadata,
    SubTask,
)
from rubric_workflow.schemas.common import EvidenceItem
from rubric_workflow.services.fusion import RubricFusionService
from rubric_workflow.services.guardrail import TruthfulnessGuardrail
from rubric_workflow.schemas.solution import (
    Formalization,
    InterpretationSpec,
    MethodSpec,
    ModelingPlan,
    ProblemUnderstanding,
    SolutionSummary,
    ValidationSpec,
)
from rubric_workflow.services.io import read_json, write_json
from rubric_workflow.services.refinement import AutoRubricRefiner
from rubric_workflow.workflow.round import run_iteration_round


HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
P_TAG_RE = re.compile(r"\bP[1-5]\b", re.IGNORECASE)
FILE_RE = re.compile(r"\b[\w./-]+\.(?:xlsx|xls|json|csv|md|txt|log)\b", re.IGNORECASE)


def _build_problem_spec(problem_id: str, problem_analysis_text: str | None = None) -> ProblemSpec:
    raw_text = (
        "2025A mathematical modeling problem about UAV smoke-screen interference against missiles. "
        "Tasks cover P1 fixed-parameter calculation, P2 single-UAV single-bomb optimization, "
        "P3 single-UAV three-bomb scheduling, P4 multi-UAV single-bomb coordination, and "
        "P5 five-UAV multi-missile scheduling."
    )
    if problem_analysis_text and problem_analysis_text.strip():
        raw_text = f"{raw_text}\n\nShared problem analysis:\n{problem_analysis_text.strip()}"
    return ProblemSpec(
        problem_id=problem_id,
        title=problem_id,
        raw_text=raw_text,
        subtasks=[
            SubTask(subtask_id="P1", description="Compute fixed-parameter occlusion duration for FY1 versus M1.", task_type="calculation"),
            SubTask(subtask_id="P2", description="Optimize FY1 single-bomb strategy against M1.", task_type="optimization"),
            SubTask(subtask_id="P3", description="Optimize FY1 three-bomb strategy against M1.", task_type="optimization"),
            SubTask(subtask_id="P4", description="Optimize FY1/FY2/FY3 one-bomb-each strategy against M1.", task_type="optimization"),
            SubTask(subtask_id="P5", description="Optimize five-UAV multi-bomb strategy against M1/M2/M3.", task_type="optimization"),
        ],
        constraints=[
            "UAV speed 70-140 m/s and straight-line flight after choosing direction.",
            "Smoke cloud effective radius 10 m and effective duration 20 s.",
            "Bomb follows projectile motion after release.",
            "Same-UAV release interval at least 1 s.",
        ],
        deliverables=[
            "Question-wise results for P1-P5.",
            "Template-aligned spreadsheets result1.xlsx, result2.xlsx, result3.xlsx where required.",
            "Structured evidence for modeling assumptions, constraints, and validation.",
        ],
        obligations=[
            "Identify objectives, constraints, assumptions, and deliverables correctly.",
            "Provide executable formalization tied to the problem.",
            "Show branch-aligned modeling evidence and result reuse.",
            "Report results and artifacts in usable structured form.",
            "Include validation, sensitivity, feasibility, or limitation evidence.",
        ],
    )


def _find_report_path(output_dir: Path) -> Path:
    candidates = [
        output_dir / "results" / "submission_report.md",
        output_dir / "results" / "solution_report.md",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    matches = sorted((output_dir / "results").glob("*report*.md"))
    if matches:
        return matches[0]
    raise FileNotFoundError(f"No report markdown found under {output_dir}")


def _parse_sections(text: str) -> list[dict[str, object]]:
    sections: list[dict[str, object]] = []
    current: dict[str, object] | None = None
    for line in text.splitlines():
        match = HEADING_RE.match(line.strip())
        if match:
            if current is not None:
                current["content"] = "\n".join(current["lines"]).strip()
                sections.append(current)
            current = {"level": len(match.group(1)), "title": match.group(2).strip(), "lines": []}
            continue
        if current is None:
            current = {"level": 0, "title": "root", "lines": []}
        current["lines"].append(line)
    if current is not None:
        current["content"] = "\n".join(current["lines"]).strip()
        sections.append(current)
    return sections


def _title_matches(title: str, patterns: tuple[str, ...]) -> bool:
    lowered = title.lower()
    return any(pattern.lower() in lowered for pattern in patterns)


def _section_content(sections: list[dict[str, object]], *patterns: str) -> str:
    matches = [
        str(section.get("content", "")).strip()
        for section in sections
        if _title_matches(str(section.get("title", "")), patterns)
    ]
    return "\n\n".join(item for item in matches if item)


def _clean_list_items(text: str) -> list[str]:
    items: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith(("- ", "* ")):
            item = line[2:].strip()
        else:
            numbered = re.match(r"^\d+[.)]\s+(.*)$", line)
            if numbered:
                item = numbered.group(1).strip()
            elif line.startswith("|") and line.count("|") >= 2:
                cells = [cell.strip() for cell in line.strip("|").split("|")]
                if cells and cells[0] not in {"约束编号", "---", "变量"}:
                    item = " | ".join(cells[: min(len(cells), 4)])
                else:
                    continue
            else:
                continue
        if item and item not in items:
            items.append(item)
    return items


def _paragraph_excerpt(text: str, limit: int = 600) -> str:
    compact = re.sub(r"\s+", " ", text).strip()
    if len(compact) <= limit:
        return compact
    return compact[: limit - 3] + "..."


def _infer_method_family(branch_id: str) -> str:
    if "geometry" in branch_id:
        return "geometry_first"
    if "decomposition" in branch_id:
        return "decomposition_optimization"
    if "heuristic" in branch_id:
        return "heuristic_search"
    if "robust" in branch_id:
        return "multiobjective_robust"
    return "modeling"


def _infer_method_tags(branch_id: str, report_text: str) -> list[str]:
    tags: list[str] = []
    branch_tags = {
        "geometry_first": ["geometry", "physics", "simulation", "reuse"],
        "decomposition_optimization": ["decomposition", "layered", "optimization", "reuse"],
        "heuristic_search": ["heuristic", "global_search", "optimization"],
        "multiobjective_robust": ["robust", "multiobjective", "sensitivity"],
    }
    for tag in branch_tags.get(_infer_method_family(branch_id), []):
        if tag not in tags:
            tags.append(tag)
    lowered = report_text.lower()
    for keyword in ["differential_evolution", "sensitivity_analysis", "convergence", "geometry", "kernel"]:
        if keyword.replace("_", " ") in lowered or keyword in lowered:
            tags.append(keyword)
    return list(dict.fromkeys(tags))


def _detect_algorithm(method_text: str) -> str | None:
    lowered = method_text.lower()
    if "差分进化" in method_text or "differential evolution" in lowered:
        return "Differential Evolution"
    if "随机采样" in method_text and "差分进化" in method_text:
        return "Random Sampling + Differential Evolution"
    if "网格" in method_text:
        return "Grid Search"
    return None


def _extract_output_files(results_dir: Path, report_text: str) -> list[str]:
    files = [path.name for path in results_dir.iterdir() if path.is_file()]
    report_files = FILE_RE.findall(report_text)
    merged = list(dict.fromkeys(sorted(files) + report_files))
    return merged


def _build_evidence_map(sections: list[dict[str, object]], output_files: list[str]) -> list[EvidenceItem]:
    evidence: list[EvidenceItem] = []
    slots = [
        ("objectives", ("优化目标", "问题重述", "problem statement")),
        ("constraints", ("约束", "constraint")),
        ("assumptions", ("假设", "assumption")),
        ("formalization", ("数学模型", "目标函数", "完整约束方程组")),
        ("subproblem_decomposition", ("子问题拆解", "分解架构", "五层分解架构")),
        ("algorithm_design", ("算法设计", "求解方法", "algorithm")),
        ("results", ("结果", "最终目标值", "最优决策变量表")),
        ("validation", ("验证", "一致性检验", "收敛性分析", "敏感性分析")),
        ("limitations", ("局限性", "limitations")),
        ("deliverables", ("输出文件清单", "evidence", "证据")),
    ]
    for slot, patterns in slots:
        content = _section_content(sections, *patterns)
        if content:
            evidence.append(
                EvidenceItem(
                    slot=slot,
                    evidence_text=_paragraph_excerpt(content),
                    source_section=" / ".join(patterns),
                    confidence="high" if slot in {"constraints", "formalization", "results"} else "medium",
                )
            )
    if output_files:
        evidence.append(
            EvidenceItem(
                slot="output_files",
                evidence_text=", ".join(output_files),
                source_section="results directory",
                confidence="high",
            )
        )
    return evidence


def _build_submission(problem_id: str, branch_id: str, output_dir: Path) -> SolutionSubmission:
    report_path = _find_report_path(output_dir)
    report_text = report_path.read_text(encoding="utf-8")
    sections = _parse_sections(report_text)
    results_dir = output_dir / "results"

    objective_text = _section_content(sections, "1.1", "优化目标")
    constraints_text = _section_content(sections, "1.2", "已知条件与约束", "约束满足检查表")
    assumptions_text = _section_content(sections, "1.4", "关键假设")
    plan_text = _section_content(sections, "2.3", "子问题拆解", "分解架构")
    variables_text = _section_content(sections, "2.1", "符号说明", "变量范围")
    formalization_text = _section_content(sections, "2.2", "数学模型", "目标函数", "约束条件", "完整约束方程组")
    method_text = _section_content(sections, "3.1", "算法设计", "3.2", "算法参数全公开", "3.3", "求解流程")
    results_text = _section_content(sections, "4.1", "4.2", "4.3", "4.4", "结果")
    validation_text = _section_content(sections, "5.1", "5.2", "5.3", "验证")
    conclusions_text = _section_content(sections, "6.1", "主要结论")
    limitations_text = _section_content(sections, "6.2", "局限性")
    deliverables_text = _section_content(sections, "7.2", "7.4", "证据", "输出文件清单")
    output_files = _extract_output_files(results_dir, report_text)

    method_family = _infer_method_family(branch_id)
    method_tags = _infer_method_tags(branch_id, report_text)
    validation_types: list[str] = []
    if "一致性" in validation_text or "consistency" in validation_text.lower():
        validation_types.append("consistency_check")
    if "收敛" in validation_text or "convergence" in validation_text.lower():
        validation_types.append("convergence_analysis")
    if "敏感性" in validation_text or "sensitivity" in validation_text.lower():
        validation_types.append("sensitivity_analysis")

    summary = SolutionSummary(
        main_approach=_paragraph_excerpt(plan_text or method_text or results_text, 320) or None,
        method_tags=method_tags,
        claimed_strengths=[
            item
            for item in [
                "Branch-aligned modeling structure is explicit in the report.",
                "Structured result artifacts are present in the results directory." if output_files else "",
                "Validation section is explicitly documented." if validation_text else "",
            ]
            if item
        ],
        self_reported_weaknesses=_clean_list_items(limitations_text),
    )
    problem_understanding = ProblemUnderstanding(
        objectives=_clean_list_items(objective_text) or [_paragraph_excerpt(objective_text, 280)] if objective_text else [],
        constraints=_clean_list_items(constraints_text) or [_paragraph_excerpt(constraints_text, 320)] if constraints_text else [],
        assumptions=_clean_list_items(assumptions_text) or [_paragraph_excerpt(assumptions_text, 320)] if assumptions_text else [],
    )
    modeling_plan = ModelingPlan(
        chosen_subproblems=[
            item
            for item in _clean_list_items(plan_text)
            if P_TAG_RE.search(item) or "Layer" in item or "层" in item
        ] or ([item for item in plan_text.splitlines() if P_TAG_RE.search(item)][:8] if plan_text else []),
        rationale=_paragraph_excerpt(plan_text, 500) or None,
        alternatives_considered=[],
    )
    formalization = Formalization(
        variables=_clean_list_items(variables_text) or ([item.strip() for item in variables_text.splitlines() if item.strip()][:8] if variables_text else []),
        objective=_paragraph_excerpt(_section_content(sections, "目标函数", "2.2.3") or formalization_text, 320) or None,
        constraints=_clean_list_items(_section_content(sections, "约束条件", "完整约束方程组")) or (_clean_list_items(formalization_text)[:12] if formalization_text else []),
    )
    method = MethodSpec(
        family=method_family,
        algorithm=_detect_algorithm(method_text),
        rationale=_paragraph_excerpt(method_text, 500) or None,
    )

    results: list[str] = []
    if results_text:
        results.extend(_clean_list_items(results_text))
        results.append(_paragraph_excerpt(results_text, 500))
    if conclusions_text:
        results.extend(_clean_list_items(conclusions_text))
    results.extend(output_files)
    results = list(dict.fromkeys(item for item in results if item))

    validation = ValidationSpec(
        performed=bool(validation_text),
        types=validation_types,
        details=_paragraph_excerpt(validation_text, 600) or None,
    )
    interpretation = InterpretationSpec(
        practical_implications=_clean_list_items(conclusions_text),
        limitations=_clean_list_items(limitations_text) or ([_paragraph_excerpt(limitations_text, 500)] if limitations_text else []),
        future_improvements=[],
    )
    evidence_map = _build_evidence_map(sections, output_files)
    if deliverables_text:
        evidence_map.append(
            EvidenceItem(
                slot="deliverable_alignment",
                evidence_text=_paragraph_excerpt(deliverables_text, 500),
                source_section="deliverables",
                confidence="high",
            )
        )

    submission = SolutionSubmission(
        submission_id=f"{branch_id}_sub_001",
        problem_id=problem_id,
        solver_metadata=SolverMetadata(
            solver_name="external_solver_report_ingest",
            solver_version="report_adapter_v1",
            run_id=branch_id,
            tags=method_tags,
        ),
        solution_package=SolutionPackage(
            solution_id=f"{branch_id}_sol_001",
            summary=summary,
            problem_understanding=problem_understanding,
            modeling_plan=modeling_plan,
            formalization=formalization,
            method=method,
            results=results,
            validation=validation,
            interpretation=interpretation,
            evidence_map=evidence_map,
        ),
    )
    return submission


def _synthesize_forced_cases(rubric: Rubric, submission: SolutionSubmission) -> list[CounterexampleCase]:
    cases: list[CounterexampleCase] = []
    index = 1
    for dimension in rubric.dimensions:
        for criterion in dimension.criteria:
            if criterion.granularity_level != 0:
                continue
            if len(criterion.required_evidence) < 2:
                continue
            evidence = list(criterion.required_evidence[:4])
            cases.append(
                CounterexampleCase(
                    case_id=f"forced_case_{index:03d}",
                    type="ambiguous_scoring",
                    submission_id=submission.submission_id,
                    solution_id=submission.solution_package.solution_id,
                    rubric_id=rubric.rubric_id,
                    symptom=(
                        f"Criterion {criterion.criterion_id} ({criterion.name}) is still coarse and bundles "
                        "multiple evidence obligations into one score."
                    ),
                    suspected_cause=(
                        "Force one local coarse-to-fine refinement because the current round produced no "
                        "accepted proposals, but the rubric still has multi-obligation level-0 criteria."
                    ),
                    evidence=evidence,
                )
            )
            index += 1
    return cases


def _run_forced_refinement(
    *,
    rubric: Rubric,
    submission: SolutionSubmission,
    branch_root: Path,
    evaluations: list,
    feedbacks: list,
) -> dict[str, object]:
    forced_root = branch_root / "forced_refinement"
    cases = _synthesize_forced_cases(rubric, submission)
    refiner = AutoRubricRefiner()
    guardrail = TruthfulnessGuardrail()
    fusion = RubricFusionService()

    proposals = refiner.propose(
        rubric,
        cases,
        [submission],
        [submission.solution_package],
        evaluations,
        feedbacks,
        round_index=1,
    )
    accepted = []
    rejected = []
    for proposal in proposals:
        ok, reasons = guardrail.validate(rubric, proposal)
        if ok:
            accepted.append(proposal)
        else:
            rejected.append({"proposal": proposal.model_dump(mode="json"), "reasons": reasons})
    fusion_artifact = fusion.fuse(rubric, accepted)

    write_json(forced_root / "cases.json", [item.model_dump(mode="json") for item in cases])
    write_json(forced_root / "proposals.json", [item.model_dump(mode="json") for item in proposals])
    write_json(forced_root / "rejected_proposals.json", rejected)
    write_json(forced_root / "fusion_artifact.json", fusion_artifact.model_dump(mode="json"))
    write_json(forced_root / "fused_rubric.json", fusion_artifact.fused_rubric.model_dump(mode="json"))

    summary = {
        "forced_cases": len(cases),
        "generated_proposals": len(proposals),
        "accepted_proposals": len(accepted),
        "rejected_proposals": len(rejected),
        "fused_rubric_id": fusion_artifact.fused_rubric_id,
        "output_dir": str(forced_root),
    }
    write_json(forced_root / "summary.json", summary)
    return summary


def run_report_evaluations(
    *,
    root_dir: str | Path,
    problem_id: str,
    branch_ids: list[str],
    output_root: str | Path | None = None,
    force_refine_on_no_cases: bool = False,
    problem_analysis_path: str | Path | None = None,
) -> dict:
    root = Path(root_dir).resolve()
    run_root = Path(output_root).resolve() if output_root else root / "report_evaluations"
    run_root.mkdir(parents=True, exist_ok=True)
    problem_analysis_text = None
    if problem_analysis_path:
        problem_analysis_text = Path(problem_analysis_path).read_text(encoding="utf-8")
    problem = _build_problem_spec(problem_id, problem_analysis_text)
    summaries: list[dict[str, object]] = []

    for branch_id in branch_ids:
        rubric_path = root / "rubrics" / f"{branch_id}.json"
        output_dir = root / f"output_{branch_id}"
        if not rubric_path.exists():
            raise FileNotFoundError(f"Rubric not found: {rubric_path}")
        if not output_dir.exists():
            raise FileNotFoundError(f"Branch output directory not found: {output_dir}")

        rubric = Rubric.model_validate(read_json(rubric_path))
        submission = _build_submission(problem_id, branch_id, output_dir)
        branch_root = run_root / branch_id / "round_01"
        write_json(branch_root / "submissions" / f"{submission.submission_id}.json", submission.model_dump(mode="json"))
        summary, artifact = run_iteration_round(
            problem=problem,
            rubric=rubric,
            submissions=[submission],
            output_root=str(branch_root),
            round_index=1,
            expected_next_submissions_path=str(run_root / branch_id / "round_02" / "incoming" / "submissions.json"),
        )
        forced_refinement_summary = None
        if force_refine_on_no_cases and not artifact.accepted_proposals:
            forced_refinement_summary = _run_forced_refinement(
                rubric=rubric,
                submission=submission,
                branch_root=branch_root,
                evaluations=artifact.evaluations,
                feedbacks=artifact.feedbacks,
            )
        summaries.append(
            {
                "branch_id": branch_id,
                "rubric_path": str(rubric_path),
                "report_dir": str(output_dir),
                "round_output": str(branch_root),
                "summary": summary,
                "forced_refinement": forced_refinement_summary,
            }
        )

    manifest = {
        "root_dir": str(root),
        "problem_id": problem_id,
        "output_root": str(run_root),
        "branches": summaries,
    }
    write_json(run_root / "manifest.json", manifest)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root-dir", required=True)
    parser.add_argument("--problem-id", required=True)
    parser.add_argument("--branches", nargs="+", required=True)
    parser.add_argument("--output-root", default=None)
    parser.add_argument("--problem-analysis", default=None)
    parser.add_argument("--use-llm-scorer", action="store_true")
    parser.add_argument("--use-llm-feedback", action="store_true")
    parser.add_argument("--force-refine-on-no-cases", action="store_true")
    args = parser.parse_args()

    if args.use_llm_scorer:
        os.environ["RUBRIC_USE_LLM_SCORER"] = "1"
    if args.use_llm_feedback:
        os.environ["RUBRIC_USE_LLM_FEEDBACK"] = "1"

    manifest = run_report_evaluations(
        root_dir=args.root_dir,
        problem_id=args.problem_id,
        branch_ids=args.branches,
        output_root=args.output_root,
        force_refine_on_no_cases=args.force_refine_on_no_cases,
        problem_analysis_path=args.problem_analysis,
    )
    print(manifest)


if __name__ == "__main__":
    main()
