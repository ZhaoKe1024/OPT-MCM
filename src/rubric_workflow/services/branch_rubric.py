from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from rubric_workflow.schemas import Criterion, Dimension, Rubric, RubricProvenance
from rubric_workflow.services.env import load_app_config
from rubric_workflow.services.io import write_json
from rubric_workflow.services.llm_client import LLMClientError, OpenAICompatibleClient


DEFAULT_RUBRIC_SYSTEM_PROMPT = """You generate initial coarse rubrics for mathematical modeling problems.

Rules:
- Output a JSON object compatible with the repository Rubric schema.
- Keep the rubric coarse-grained and obligation-oriented.
- Do not bind full credit to one named algorithm.
- Reward evidence, formulation quality, validation, and deliverable compliance.
- Reflect the branch-specific implementation direction, but keep equivalent valid methods scoreable.
- Use 4 to 6 dimensions.
- Each dimension should have 1 to 3 criteria.
- Do not use coarse 0/1/2/3 score-anchor prose.
- Each criterion should instead have a numeric full_score and a short scoring_guidance that explains how points are earned or lost.
- Keep the criterion count limited, but make each criterion concrete enough to support later refinement.
- Put branch-specific emphasis into one criterion instead of rewriting the whole rubric around a method name.
- All weights must be non-negative and sum to 1.0.
- Inside JSON string values, do not use ASCII double quotes `"` for emphasis or scare quotes.
- If you need quotes inside prose, use Chinese quotes “...”, single quotes '...', or parentheses instead.
"""


@dataclass(frozen=True)
class PromptBranchContext:
    prompt_path: Path
    branch_id: str
    branch_label: str
    method_family: str
    rationale: str


def _safe_slug(text: str) -> str:
    slug = re.sub(r"[^0-9A-Za-z_]+", "_", text.strip()).strip("_").lower()
    return slug or "branch"


def _extract_branch_context(prompt_path: Path, prompt_text: str) -> PromptBranchContext:
    branch_id = prompt_path.stem
    branch_label = branch_id
    method_family = "general"
    rationale = ""

    patterns = {
        "branch_id": r"方向编号[：:]\s*(.+)",
        "branch_label": r"方向名称[：:]\s*(.+)",
        "method_family": r"方法家族[：:]\s*(.+)",
        "rationale": r"核心思路[：:]\s*(.+)",
    }
    values: dict[str, str] = {}
    for key, pattern in patterns.items():
        match = re.search(pattern, prompt_text)
        if match:
            values[key] = match.group(1).strip()

    if values.get("branch_id"):
        branch_id = values["branch_id"]
    else:
        name_match = re.match(r"\d+_(.+)", prompt_path.stem)
        if name_match:
            branch_id = name_match.group(1)

    branch_label = values.get("branch_label", branch_label)
    method_family = values.get("method_family", method_family)
    rationale = values.get("rationale", rationale)
    return PromptBranchContext(
        prompt_path=prompt_path,
        branch_id=branch_id,
        branch_label=branch_label,
        method_family=method_family,
        rationale=rationale,
    )


def _extract_subtasks(problem_analysis_text: str) -> list[str]:
    matches = re.findall(r"###\s*问题[一二三四五六七八九十].*?\n\n- \*\*原文表述\*\*[:：](.+)", problem_analysis_text)
    if matches:
        return [re.sub(r"\s+", " ", item).strip() for item in matches[:6]]
    fallback = re.findall(r"问题[1-9一二三四五六七八九十][^\n]*", problem_analysis_text)
    unique: list[str] = []
    for item in fallback:
        clean = re.sub(r"\s+", " ", item).strip()
        if clean not in unique:
            unique.append(clean)
    return unique[:6]


def _extract_bullets(problem_analysis_text: str, header_keywords: Iterable[str], limit: int) -> list[str]:
    lines = problem_analysis_text.splitlines()
    selected: list[str] = []
    capture = False
    for raw in lines:
        line = raw.strip()
        if line.startswith("##") or line.startswith("###"):
            capture = any(keyword in line for keyword in header_keywords)
            continue
        if capture and (line.startswith("- ") or line.startswith("* ") or line.startswith("|")):
            if line.startswith("|"):
                continue
            selected.append(line[2:].strip())
            if len(selected) >= limit:
                break
    return selected


def _criterion(
    *,
    criterion_id: str,
    name: str,
    description: str,
    full_score: float,
    required_evidence: list[str],
    acceptable_variants: list[str],
    failure_modes: list[str],
    scoring_guidance: str,
    truthfulness_notes: list[str],
) -> Criterion:
    return Criterion(
        criterion_id=criterion_id,
        name=name,
        description=description,
        full_score=full_score,
        required_evidence=required_evidence,
        acceptable_variants=acceptable_variants,
        failure_modes=failure_modes,
        score_anchors={},
        scoring_guidance=scoring_guidance,
        truthfulness_notes=truthfulness_notes,
    )


class BaselineBranchRubricBuilder:
    def build(self, *, prompt_context: PromptBranchContext, prompt_text: str, problem_analysis_text: str) -> Rubric:
        subtasks = _extract_subtasks(problem_analysis_text)

        branch_focus = self._branch_focus(prompt_context)
        branch_variants = self._branch_variants(prompt_context)
        task_evidence = subtasks[:3] if subtasks else ["Question-wise decomposition", "Use of official parameters", "Mapping to required deliverables"]

        dimensions = [
            Dimension(
                dimension_id="D1",
                name="Problem Understanding",
                weight=0.20,
                criteria=[
                    _criterion(
                        criterion_id="D1_C1",
                        name="Task and Subproblem Recognition",
                        description="The submission should correctly reconstruct the modeling task, subproblems, and target outputs from the official materials.",
                        full_score=10,
                        required_evidence=["Core task statement", "Subproblem breakdown", "Target outputs or deliverables"],
                        acceptable_variants=["Direct decomposition by official questions", "Equivalent task grouping with preserved scope"],
                        failure_modes=["Misstates a subproblem", "Omits a required deliverable", "Confuses objective with method"],
                        scoring_guidance="Award most points when the task decomposition and required outputs are reconstructed correctly and can support the rest of the solution. Deduct heavily for misstated objectives, missing subproblems, or missing deliverable obligations.",
                        truthfulness_notes=["Do not require a specific modeling vocabulary if the meaning is correct."],
                    ),
                    _criterion(
                        criterion_id="D1_C2",
                        name="Constraint and Assumption Control",
                        description="The submission should identify key constraints and state any additional assumptions explicitly and coherently.",
                        full_score=10,
                        required_evidence=[
                            "Key constraints from the official statement",
                            "Assumptions and scope choices",
                            "Coordinate, unit, or parameter consistency",
                            "Deliverable-specific execution rules",
                        ],
                        acceptable_variants=["Explicit assumption list", "Constraint-aware model notes", "Physics or business rule checklist"],
                        failure_modes=["Ignores hard constraints", "Uses hidden assumptions without saying so", "Contradicts the official setup"],
                        scoring_guidance="Award most points when hard constraints, assumptions, units, and scope choices are explicit and internally consistent. Deduct for hidden assumptions, weak constraint tracking, or contradictions with the official setup.",
                        truthfulness_notes=["Equivalent formulations should remain scoreable if they preserve the official constraints."],
                    ),
                ],
            ),
            Dimension(
                dimension_id="D2",
                name="Model Construction",
                weight=0.28,
                criteria=[
                    _criterion(
                        criterion_id="D2_C1",
                        name="Executable Formulation",
                        description="The submission should provide an executable model, scoring function, simulation kernel, or equivalent formal decision mechanism.",
                        full_score=14,
                        required_evidence=["Variables or state definitions", "Objective or scoring target", "Governing relations or executable logic"],
                        acceptable_variants=["Optimization formulation", "Simulation-based evaluator", "Heuristic scoring-and-selection mechanism"],
                        failure_modes=["Only names a method", "Pieces are not connected into an executable process", "Physical or logical relations are inconsistent"],
                        scoring_guidance="Award most points when the model can actually drive computation or decision-making and its pieces connect coherently. Deduct for method-name-only descriptions, missing governing logic, or inconsistent executable structure.",
                        truthfulness_notes=["Do not require closed-form optimization if an equivalent executable mechanism is provided."],
                    ),
                    _criterion(
                        criterion_id="D2_C2",
                        name="Problem-Specific Fidelity",
                        description="The submission should reflect the structure of this problem rather than generic optimization rhetoric.",
                        full_score=14,
                        required_evidence=task_evidence + ["Template or output-format alignment"],
                        acceptable_variants=["Question-by-question design", "Reusable shared core plus question-specific wrappers"],
                        failure_modes=["Generic discussion detached from the given problem", "Important geometry, dynamics, or template requirements are missing"],
                        scoring_guidance="Award most points when the formulation is clearly tied to this problem's actual entities, constraints, and outputs. Deduct for generic rhetoric, weak grounding, or missing problem-specific obligations that materially affect correctness.",
                        truthfulness_notes=["Grounding can be shown through code, formulas, or structured artifacts."],
                    ),
                ],
            ),
            Dimension(
                dimension_id="D3",
                name="Branch-Aligned Strategy",
                weight=0.20,
                criteria=[
                    _criterion(
                        criterion_id="D3_C1",
                        name="Direction Fit",
                        description=branch_focus,
                        full_score=20,
                        required_evidence=self._branch_required_evidence(prompt_context),
                        acceptable_variants=branch_variants,
                        failure_modes=self._branch_failure_modes(prompt_context),
                        scoring_guidance="Award most points when the declared branch direction materially shapes the solution and is supported by concrete reusable evidence. Deduct for superficial branch labeling, missing branch-specific artifacts, or branch claims that are not borne out by the actual method.",
                        truthfulness_notes=["Branch alignment should not override correctness or feasibility.", "Equivalent variants within the same direction family should remain scoreable."],
                    )
                ],
            ),
            Dimension(
                dimension_id="D4",
                name="Results and Deliverables",
                weight=0.17,
                criteria=[
                    _criterion(
                        criterion_id="D4_C1",
                        name="Result Completeness",
                        description="The submission should provide the required outputs for the official questions and file templates in a usable form.",
                        full_score=17,
                        required_evidence=["Question-wise results", "Structured output files", "Template-compliant deliverables where required"],
                        acceptable_variants=["Structured JSON plus referenced files", "Spreadsheet outputs plus summary artifacts"],
                        failure_modes=["Missing question outputs", "Template files are absent", "Outputs exist but cannot be mapped back to required deliverables"],
                        scoring_guidance="Award most points when required outputs are complete, usable, and clearly mapped to the official deliverables. Deduct for missing files, partial outputs, or artifacts that cannot be connected back to the required submission targets.",
                        truthfulness_notes=["A solution should not receive full credit on rhetoric alone if artifacts are missing."],
                    )
                ],
            ),
            Dimension(
                dimension_id="D5",
                name="Verification and Robustness",
                weight=0.15,
                criteria=[
                    _criterion(
                        criterion_id="D5_C1",
                        name="Checking and Risk Awareness",
                        description="The submission should validate reasonableness, feasibility, and sensitivity or explicitly record important unresolved risks.",
                        full_score=15,
                        required_evidence=[
                            "Constraint or feasibility checks",
                            "Reasonableness checks against the problem setting",
                            "Sensitivity, restart, or robustness comparison when relevant",
                            "Explicit limitation or risk notes",
                        ],
                        acceptable_variants=["Feasibility checks", "Seed comparisons", "Sensitivity analysis", "Explicit limitation log"],
                        failure_modes=["No verification", "Known risks are ignored", "Results violate obvious constraints or physical logic without discussion"],
                        scoring_guidance="Award most points when verification work directly checks feasibility, consistency, sensitivity, or obvious failure risks of the reported result. Deduct for absent checking, ignored known risks, or unsupported confidence claims.",
                        truthfulness_notes=["A limitation discussion can earn partial credit, but not replace missing core verification."],
                    )
                ],
            ),
        ]

        return Rubric(
            rubric_id=f"{_safe_slug(prompt_context.branch_id)}_coarse_rubric_v1",
            dimensions=dimensions,
            hard_constraints=[
                "Do not bind full credit to a single named algorithm.",
                "Equivalent valid approaches within the branch family should remain scoreable.",
                "Feasibility, constraint compliance, and deliverable completeness cannot be replaced by method naming.",
            ],
            provenance=RubricProvenance(source="branch_prompt_bootstrap_baseline", version=1),
        )

    def _branch_focus(self, prompt_context: PromptBranchContext) -> str:
        family = prompt_context.method_family.lower()
        if "heuristic" in family:
            return "The submission should build a stable black-box evaluator and use reproducible heuristic global search to obtain feasible, high-quality candidate solutions."
        if "decomposition" in family:
            return "The submission should decompose the problem into reusable stages and show how later stages inherit results or interfaces from earlier ones."
        if "robust" in family:
            return "The submission should explicitly manage ambiguity and robustness, comparing candidate solutions across plausible interpretations or perturbations."
        if "physics" in family:
            return "The submission should prioritize a reliable physical or geometric core model and reuse it consistently across subproblems."
        return "The submission should follow the declared branch direction with concrete, reusable modeling evidence."

    def _branch_required_evidence(self, prompt_context: PromptBranchContext) -> list[str]:
        family = prompt_context.method_family.lower()
        if "heuristic" in family:
            return ["Black-box evaluator design", "Search log or candidate ranking", "Feasibility filtering records", "Multi-seed or restart comparison"]
        if "decomposition" in family:
            return ["Layered interface or stage definition", "Reuse trace across questions", "Constraint inheritance across stages"]
        if "robust" in family:
            return ["Sensitivity or ambiguity comparison", "Chosen robust solution rationale", "Tradeoff record"]
        if "physics" in family:
            return ["Core physical or geometric criterion", "Shared simulation kernel", "Local verification snapshots"]
        return ["Branch-specific evidence", "Implementation trace", "Supporting validation"]

    def _branch_variants(self, prompt_context: PromptBranchContext) -> list[str]:
        family = prompt_context.method_family.lower()
        if "heuristic" in family:
            return ["Random restart search", "Greedy initialization plus local improvement", "Block search with feasibility filtering"]
        if "decomposition" in family:
            return ["Single-bomb core plus multi-bomb extension", "Layer-by-layer reuse", "Modular stage optimization"]
        if "robust" in family:
            return ["Sensitivity-driven selection", "Scenario comparison", "Ambiguity-aware robust choice"]
        if "physics" in family:
            return ["Geometry-first evaluator", "Trajectory-and-occlusion simulation", "Physics-kernel-first optimization"]
        return ["Equivalent branch-consistent strategy"]

    def _branch_failure_modes(self, prompt_context: PromptBranchContext) -> list[str]:
        family = prompt_context.method_family.lower()
        if "heuristic" in family:
            return ["Search is reported without a stable evaluator", "No reproducibility evidence", "Best candidate is infeasible"]
        if "decomposition" in family:
            return ["Stages are listed but not connected", "Later results do not reuse earlier outputs", "Stage decomposition hides missing logic"]
        if "robust" in family:
            return ["Robustness is claimed without comparison evidence", "One interpretation is silently hard-coded", "Tradeoffs are not documented"]
        if "physics" in family:
            return ["Core geometry or physics criterion is unclear", "Physical consistency is broken", "Question-specific logic diverges from the shared core without explanation"]
        return ["Branch alignment is superficial"]


class LLMBranchRubricBuilder:
    def __init__(self, dotenv_path: str | Path = ".env"):
        self.config = load_app_config(dotenv_path).llm
        self.client = OpenAICompatibleClient(self.config)

    def build(self, *, prompt_context: PromptBranchContext, prompt_text: str, problem_analysis_text: str) -> Rubric:
        payload = self.client.chat_json(
            DEFAULT_RUBRIC_SYSTEM_PROMPT,
            self._build_user_prompt(prompt_context, prompt_text, problem_analysis_text),
        )
        rubric = Rubric.model_validate(self._normalize_payload(payload, prompt_context))
        return self._normalize_weights(rubric)

    def _build_user_prompt(self, prompt_context: PromptBranchContext, prompt_text: str, problem_analysis_text: str) -> str:
        return f"""Generate one initial coarse rubric for this solver branch.

Target branch:
- branch_id: {prompt_context.branch_id}
- branch_label: {prompt_context.branch_label}
- method_family: {prompt_context.method_family}
- rationale: {prompt_context.rationale}

Use the prompt and shared analysis below.
The rubric should be problem-specific but still coarse enough for later refinement.
It should reward evidence and obligation satisfaction, not only algorithm naming.
Do not use 0/1/2/3 score anchors.
Instead, for each criterion provide:
- full_score: a numeric maximum score
- scoring_guidance: a short description of how points are earned or lost

Return JSON only.
- Inside JSON string values, do not use ASCII double quotes `"` for emphasis or scare quotes.
- If you need quotes inside prose, use Chinese quotes “...”, single quotes '...', or parentheses instead.

Prompt:
--- BEGIN BRANCH PROMPT ---
{prompt_text}
--- END BRANCH PROMPT ---

Problem analysis:
--- BEGIN PROBLEM ANALYSIS ---
{problem_analysis_text}
--- END PROBLEM ANALYSIS ---
"""

    def _normalize_payload(self, payload: dict, prompt_context: PromptBranchContext) -> dict:
        payload = dict(payload)
        payload["rubric_id"] = payload.get("rubric_id") or f"{_safe_slug(prompt_context.branch_id)}_coarse_rubric_v1"
        payload["provenance"] = payload.get("provenance") or {"source": "branch_prompt_bootstrap_llm", "version": 1}

        dimensions = payload.get("dimensions", [])
        for d_index, dimension in enumerate(dimensions, start=1):
            dimension.setdefault("dimension_id", f"D{d_index}")
            dimension.setdefault("name", f"Dimension {d_index}")
            criteria = dimension.get("criteria", [])
            for c_index, criterion in enumerate(criteria, start=1):
                criterion.setdefault("criterion_id", f"{dimension['dimension_id']}_C{c_index}")
                criterion.setdefault("name", f"Criterion {c_index}")
                criterion.setdefault("description", "Criterion description is missing.")
                criterion.setdefault("full_score", 10.0)
                criterion.setdefault("required_evidence", [])
                criterion.setdefault("acceptable_variants", [])
                criterion.setdefault("failure_modes", [])
                criterion.setdefault("score_anchors", {})
                criterion.setdefault(
                    "scoring_guidance",
                    "Award points based on correctness, support, and obligation satisfaction. Deduct for unsupported claims, incorrect reasoning, and missing required evidence.",
                )
                criterion.setdefault("truthfulness_notes", [])
        payload.setdefault("hard_constraints", [])
        return payload

    def _normalize_weights(self, rubric: Rubric) -> Rubric:
        total = sum(d.weight for d in rubric.dimensions)
        if total <= 0:
            uniform = 1.0 / max(len(rubric.dimensions), 1)
            for dimension in rubric.dimensions:
                dimension.weight = uniform
            return rubric
        for dimension in rubric.dimensions:
            dimension.weight = round(dimension.weight / total, 6)
        return rubric


def _rubric_markdown_summary(rubric: Rubric, context: PromptBranchContext) -> str:
    lines = [
        f"# {context.branch_label}",
        "",
        f"- `branch_id`: `{context.branch_id}`",
        f"- `rubric_id`: `{rubric.rubric_id}`",
        f"- `method_family`: `{context.method_family}`",
        f"- `source_prompt`: `{context.prompt_path}`",
        "",
    ]
    for dimension in rubric.dimensions:
        lines.extend([f"## {dimension.dimension_id} {dimension.name}", "", f"- weight: {dimension.weight}", ""])
        for criterion in dimension.criteria:
            lines.extend(
                [
                    f"### {criterion.criterion_id} {criterion.name}",
                    "",
                    criterion.description,
                    "",
                    f"- full_score: {criterion.full_score}",
                    f"- scoring_guidance: {criterion.scoring_guidance or 'None'}",
                    f"- required_evidence: {', '.join(criterion.required_evidence) if criterion.required_evidence else 'None'}",
                    f"- acceptable_variants: {', '.join(criterion.acceptable_variants) if criterion.acceptable_variants else 'None'}",
                    f"- failure_modes: {', '.join(criterion.failure_modes) if criterion.failure_modes else 'None'}",
                    "",
                ]
            )
    return "\n".join(lines).strip() + "\n"


def build_branch_rubric_package(
    *,
    prompts_dir: str | Path,
    problem_analysis_path: str | Path,
    output_root: str | Path | None = None,
    dotenv_path: str | Path = ".env",
    rubric_mode: str = "llm",
) -> dict:
    prompts_path = Path(prompts_dir).resolve()
    analysis_path = Path(problem_analysis_path).resolve()
    run_root = Path(output_root).resolve() if output_root else prompts_path.parent
    rubrics_dir = run_root / "rubrics"
    analyses_dir = run_root / "rubric_overview"

    prompt_files = sorted(prompts_path.glob("*.md"))
    if not prompt_files:
        raise FileNotFoundError(f"No prompt files found under {prompts_path}")

    problem_analysis_text = analysis_path.read_text(encoding="utf-8")
    baseline_builder = BaselineBranchRubricBuilder()
    llm_builder = LLMBranchRubricBuilder(dotenv_path=dotenv_path) if rubric_mode in {"auto", "llm"} else None

    rubrics_dir.mkdir(parents=True, exist_ok=True)
    analyses_dir.mkdir(parents=True, exist_ok=True)

    generated: list[dict[str, str]] = []
    overview_lines = [
        "# Branch Rubric Bootstrap",
        "",
        f"- prompts_dir: `{prompts_path}`",
        f"- problem_analysis: `{analysis_path}`",
        "",
    ]

    for prompt_path in prompt_files:
        prompt_text = prompt_path.read_text(encoding="utf-8")
        context = _extract_branch_context(prompt_path, prompt_text)
        mode = "baseline"
        if rubric_mode == "llm":
            assert llm_builder is not None
            rubric = llm_builder.build(
                prompt_context=context,
                prompt_text=prompt_text,
                problem_analysis_text=problem_analysis_text,
            )
            mode = "llm"
        elif rubric_mode == "auto":
            mode = "llm"
            try:
                assert llm_builder is not None
                rubric = llm_builder.build(
                    prompt_context=context,
                    prompt_text=prompt_text,
                    problem_analysis_text=problem_analysis_text,
                )
            except (LLMClientError, ValueError) as exc:
                rubric = baseline_builder.build(
                    prompt_context=context,
                    prompt_text=prompt_text,
                    problem_analysis_text=problem_analysis_text,
                )
                mode = f"baseline_fallback: {exc}"
        else:
            rubric = baseline_builder.build(
                prompt_context=context,
                prompt_text=prompt_text,
                problem_analysis_text=problem_analysis_text,
            )

        rubric_json_path = rubrics_dir / f"{context.branch_id}.json"
        rubric_md_path = analyses_dir / f"{context.branch_id}.md"
        write_json(rubric_json_path, rubric.model_dump(mode="json"))
        rubric_md_path.write_text(_rubric_markdown_summary(rubric, context), encoding="utf-8")

        generated.append(
            {
                "branch_id": context.branch_id,
                "branch_label": context.branch_label,
                "method_family": context.method_family,
                "prompt_path": str(prompt_path),
                "rubric_path": str(rubric_json_path),
                "overview_path": str(rubric_md_path),
                "generation_mode": mode,
            }
        )
        overview_lines.extend(
            [
                f"## {context.branch_label}",
                "",
                f"- `branch_id`: `{context.branch_id}`",
                f"- `rubric_path`: `{rubric_json_path}`",
                f"- `overview_path`: `{rubric_md_path}`",
                f"- `generation_mode`: {mode}",
                "",
            ]
        )

    manifest = {
        "prompts_dir": str(prompts_path),
        "problem_analysis_path": str(analysis_path),
        "output_root": str(run_root),
        "entries": generated,
    }
    write_json(run_root / "branch_rubric_manifest.json", manifest)
    (run_root / "branch_rubric_overview.md").write_text("\n".join(overview_lines).strip() + "\n", encoding="utf-8")
    return manifest
