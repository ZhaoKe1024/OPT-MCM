from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from rubric_workflow.services.env import load_app_config
from rubric_workflow.services.io import write_json
from rubric_workflow.services.llm_client import LLMClientError, OpenAICompatibleClient


DEFAULT_SYSTEM_PROMPT = """You are a strict mathematical-modeling evaluator.

You evaluate one solution using one consistent context window that includes:
1. shared problem analysis
2. the current rubric
3. the actual solution report

Your job is NOT to preserve the current rubric structure.
You must rewrite it into a more accurate, finer-grained rubric that is grounded in:
- the actual obligations implied by the problem
- the current branch family or solution direction
- the concrete solution steps, assumptions, calculations, constraints, validations, and anomalies in the report

Hard requirements:
- The refined rubric is for judging correctness and logical validity, not for judging whether the report is polished.
- The refined rubric must generalize to other valid solutions within the same branch family for the same problem family.
- Therefore the rubric must not bake in answer-specific implementation choices, exact iteration counts, exact sample counts, exact function names, exact layer counts, exact table layouts, or exact filenames as requirements.
- Do not reward mere presence of statements, tables, diagrams, or sections.
- A statement can be present and still be wrong; absence of narration does not by itself imply mathematical wrongness.
- Prefer criteria that require real reasoning, calculation checks, invariant checks, geometric consistency checks, constraint-feasibility checks, or audit of the solution logic.
- Only include a criterion if you are confident it corresponds to a legitimate correctness obligation.
- If you are not confident a proposed criterion is actually sound, do not include it.
- Do not use coarse generic anchors like 0/1/2/3 prose.
- Do not output a generic evaluation JSON.
- Each criterion must test a concrete claim, inference, calculation chain, feasibility condition, or result property.
- The evaluation must directly state awarded score and reasons for each criterion.
- The feedback must be solver-facing and revision-oriented, derived from the same context and the same scoring judgment.
- Be willing to give low scores where the solution is vague, unsupported, or over-claims.
- Preserve truthfulness: do not invent evidence that is not in the provided texts.

Return only valid JSON.
"""

EVALUATION_FEEDBACK_PHASE_PROMPT = """For this turn, return only a JSON object with:
- evaluation_md
- feedback_md

Do not return refined_rubric yet.
"""

REFINED_RUBRIC_PHASE_PROMPT = """Using the same context and scoring judgment already established in this conversation, now return only a JSON object with:
- refined_rubric

Do not return evaluation_md or feedback_md again.
"""

EVALUATION_FEEDBACK_RETRY_TEMPLATE = """The previous response could not be accepted.

Validation error:
{error_message}

Return only one valid JSON object.
It must include both:
- evaluation_md: non-empty markdown text in Chinese
- feedback_md: non-empty markdown text in Chinese

Do not omit fields.
Do not return refined_rubric in this turn.
"""

REFINED_RUBRIC_RETRY_TEMPLATE = """The previous response could not be accepted.

Validation error:
{error_message}

Return only one valid JSON object.
It must include:
- refined_rubric: a non-empty JSON object

Do not return evaluation_md or feedback_md in this turn.
"""


@dataclass(slots=True)
class SinglePassContext:
    problem_analysis_text: str
    rubric_text: str
    solution_report_text: str
    branch_id: str
    branch_family: str
    problem_id: str | None = None
    report_target_name: str = "solution_report.md"
    write_raw_response: bool = False


def _read_text(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8")


def build_single_pass_user_prompt(context: SinglePassContext) -> str:
    payload = {
        "task": "Refine the current rubric and evaluate the current solution in one pass.",
        "problem_id": context.problem_id,
        "branch_context": {
            "branch_id": context.branch_id,
            "branch_family": context.branch_family,
        },
        "required_output_schema": {
            "refined_rubric": {
                "rubric_id": "string",
                "rubric_summary": "string",
                "total_score": "number",
                "design_principles": ["string"],
                "criteria": [
                    {
                        "criterion_id": "string",
                        "title": "string",
                        "criterion_intent": "string",
                        "why_this_is_branch_general": "string",
                        "full_score": "number",
                        "evaluation_method": ["string"],
                        "key_checks": ["string"],
                        "failure_tests": ["string"],
                        "confidence_scope": "string",
                        "scoring_guidance": "string",
                    }
                ],
            },
            "evaluation_md": "string",
            "feedback_md": "string",
        },
        "instructions": [
            "Use one consistent context across problem analysis, current rubric, and solution report.",
            "Treat the current rubric only as the current checkpoint, not as the target structure.",
            "Build a refined rubric around cross-cutting correctness obligations that actually matter for this problem and this branch family.",
            "Prefer 6 to 10 criteria.",
            "Every criterion must be something that can distinguish true/correct from false/incorrect, or valid reasoning from invalid reasoning.",
            "Every criterion must remain applicable to another solution in the same branch family that solves the same problem correctly using different decomposition granularity, different optimizer settings, different parameter counts, or different implementation structure.",
            "Reject superficial criteria such as whether there is a section, whether there is a table, or whether reuse is merely mentioned, unless transformed into a correctness audit of actual dependence or actual consistency.",
            "Reject overfitted criteria such as exact layer counts, exact sample counts, exact iteration counts, exact function names, exact filenames, or this report's incidental formatting choices.",
            "Prefer criteria that can be checked by reasoning such as: whether the geometric criterion is mathematically valid, whether the numerical conclusions follow from the equations, whether key zero-contribution or dominance claims are actually supported, whether assignment logic is justified, whether verification claims really support the stated confidence, whether internal numbers are self-consistent.",
            "If the report claims a result improvement, check whether the claimed cause is actually consistent with the reported numbers.",
            "When possible, mentally perform spot-checks, invariance checks, consistency checks, or simple derived calculations from the provided report content.",
            "In key_checks, describe generic correctness checks, not this report's exact realized numbers or exact implementation settings.",
            "Use the current report only to decide how the current solution scores against the rubric, not to hard-code its incidental details into the rubric itself.",
            "Do not use score anchors like 0/1/2/3 paragraphs.",
            "Instead, give each criterion a full_score and a short scoring_guidance describing how points are earned or lost based on correctness, validity, and confidence.",
            "The evaluation_md must be human-readable markdown, not JSON.",
            "In evaluation_md, first give total score, then list each criterion with: title, awarded score/full score, and concrete reasons grounded in the provided texts.",
            "For each criterion, explicitly discuss whether the solution's reasoning is correct, questionable, unsupported, internally inconsistent, or likely wrong.",
            "It is acceptable to say that a claim remains unproven even if it sounds plausible.",
            "The feedback_md must also be markdown and Chinese.",
            f"The feedback_md must be directly usable as a solver prompt for revising {context.report_target_name}.",
            "Do not include any overall summary, opening remarks, closing evaluation, pleasantries, or meta commentary.",
            "Do not explain that this is feedback. Just write the prompt content itself.",
            "Do not mention rubric item ids, awarded scores, deducted scores, or phrases like 'this lost X points'.",
            "The feedback should focus on improving correctness, rigor, clarity of justification, and the usefulness of the next rubric iteration.",
            "In feedback_md, prioritize what to revise first, what claims are logically unsupported or potentially wrong, what calculations or derivations need to be added, what conclusions need to be weakened, and what concrete checks would most increase score.",
            "Group feedback into a small number of high-impact actions, not criterion-by-criterion repetition.",
            "Only request content additions when the current result may be wrong or when the existing evidence is insufficient to support the current conclusion.",
            "Do not proactively ask the solver to add extra result-validation work unless such validation is necessary to resolve a suspected error or an evidence gap in the current report.",
            "Do not proactively ask the solver to analyze causes, explore reasons, or expand discussion beyond what is needed to make the current report more correct and better supported.",
            "Use imperative revision language such as 补充, 说明, 核对, 量化, 改写, 增加一节.",
            "Each section should describe the problem, then give concrete revision instructions.",
            f"End feedback_md with one final line that directly instructs the solver to revise {context.report_target_name} accordingly.",
            "When criticizing the solution, be specific about what evidence is missing, weak, inconsistent, or suspicious.",
            "If the solution has a notable flaw such as over-claiming, unjustified assumptions, or weak support for a result, the score must reflect it.",
            "Do not quote long passages. Summarize evidence briefly.",
            "Write evaluation_md in Chinese.",
            "The refined_rubric JSON may be in English or Chinese, but be precise and branch-general.",
        ],
        "context": {
            "problem_analysis_md": context.problem_analysis_text,
            "current_rubric_json": context.rubric_text,
            "solution_report_md": context.solution_report_text,
        },
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _require_object_field(response: dict, field_name: str) -> dict:
    value = response.get(field_name)
    if not isinstance(value, dict):
        raise LLMClientError(f"LLM response missing object field: {field_name}")
    return value


def _require_non_empty_text_field(response: dict, field_name: str) -> str:
    value = str(response.get(field_name, "")).strip()
    if not value:
        raise LLMClientError(f"LLM response missing non-empty field: {field_name}")
    return value


def _validate_evaluation_feedback_response(response: dict) -> tuple[str, str]:
    evaluation_md = _require_non_empty_text_field(response, "evaluation_md")
    feedback_md = _require_non_empty_text_field(response, "feedback_md")
    return evaluation_md, feedback_md


def _validate_refined_rubric_response(response: dict) -> dict:
    return _require_object_field(response, "refined_rubric")


def _call_json_with_schema_retry(
    *,
    client: OpenAICompatibleClient,
    messages: list[dict[str, str]],
    validator,
    retry_template: str,
    max_schema_retries: int = 2,
    temperature: float | None = None,
):
    current_messages = list(messages)
    last_response: dict | None = None

    for attempt in range(max_schema_retries + 1):
        response = client.chat_json_messages(current_messages, temperature=temperature)
        last_response = response
        try:
            validated = validator(response)
            return validated, response
        except LLMClientError as exc:
            if attempt >= max_schema_retries:
                raise
            current_messages = [
                *current_messages,
                {"role": "assistant", "content": json.dumps(response, ensure_ascii=False)},
                {
                    "role": "user",
                    "content": retry_template.format(error_message=str(exc)),
                },
            ]

    raise LLMClientError(f"Failed to validate LLM response after retries: {last_response}")


def run_single_pass_context(
    *,
    context: SinglePassContext,
    dotenv_path: str | Path = ".env",
    system_prompt: str = DEFAULT_SYSTEM_PROMPT,
) -> dict:
    config = load_app_config(dotenv_path)
    client = OpenAICompatibleClient(config.llm)
    initial_messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": build_single_pass_user_prompt(context)},
        {"role": "user", "content": EVALUATION_FEEDBACK_PHASE_PROMPT},
    ]
    (evaluation_md, feedback_md), evaluation_feedback_response = _call_json_with_schema_retry(
        client=client,
        messages=initial_messages,
        validator=_validate_evaluation_feedback_response,
        retry_template=EVALUATION_FEEDBACK_RETRY_TEMPLATE,
    )

    rubric_messages = [
        *initial_messages,
        {"role": "assistant", "content": json.dumps(evaluation_feedback_response, ensure_ascii=False)},
        {"role": "user", "content": REFINED_RUBRIC_PHASE_PROMPT},
    ]
    refined_rubric, refined_rubric_response = _call_json_with_schema_retry(
        client=client,
        messages=rubric_messages,
        validator=_validate_refined_rubric_response,
        retry_template=REFINED_RUBRIC_RETRY_TEMPLATE,
        temperature=0.3,
    )

    return {
        "refined_rubric": refined_rubric,
        "evaluation_md": evaluation_md,
        "feedback_md": feedback_md,
        "raw_response": {
            "evaluation_feedback_response": evaluation_feedback_response,
            "refined_rubric_response": refined_rubric_response,
        },
    }


def load_single_pass_context(
    *,
    problem_analysis_path: str | Path,
    rubric_path: str | Path,
    solution_report_path: str | Path,
    branch_id: str,
    branch_family: str,
    problem_id: str | None = None,
    report_target_name: str = "solution_report.md",
) -> SinglePassContext:
    return SinglePassContext(
        problem_analysis_text=_read_text(problem_analysis_path),
        rubric_text=_read_text(rubric_path),
        solution_report_text=_read_text(solution_report_path),
        branch_id=branch_id,
        branch_family=branch_family,
        problem_id=problem_id,
        report_target_name=report_target_name,
    )


def write_single_pass_outputs(output_dir: str | Path, result: dict, manifest: dict) -> None:
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    write_json(out_dir / "refined_rubric.json", result["refined_rubric"])
    (out_dir / "evaluation.md").write_text(result["evaluation_md"] + "\n", encoding="utf-8")
    (out_dir / "feedback.md").write_text(result["feedback_md"] + "\n", encoding="utf-8")
    if manifest.get("write_raw_response"):
        write_json(out_dir / "response.json", result["raw_response"])
    write_json(out_dir / "manifest.json", manifest)
