#!/usr/bin/env python3
"""纯 Python 版 Solution-Rubric Co-Evolve（多线程并行分支，不依赖 Claude Code / Codex / Hermes）。

复刻 rubric_workflow.workflow.claude_solver_iterative 的 co-evolve 循环：
  - solver 侧：原版调用 Claude Code 生成/修订 solution_report.md
    本脚本改为直接调用 OpenAI 兼容 API（纯 urllib）生成/修订报告。
  - rubric 侧：复用 single_pass_core 的 single-pass 两阶段评估逻辑
    （evaluation+feedback → refined_rubric），并把 LLM 客户端替换为纯 urllib API 调用。

并行结构（与 rubric_workflow.workflow.iterative 的 max-rounds=3 语义对齐）：
  - 多个 round 顺序执行；
  - 每个 round 内使用多线程并行探索所有 active branches；
  - 所有线程结束后，主线程汇总结果并进入下一个 round。

多线程实现参考 src/common_codes/multithreading.py 的 ProcessingThread(threading.Thread)。

输出目录：runs/rubric_coevolve/<problem_name>/
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from queue import Queue

from llm_config_loader import load_llm_profile


# ---------------------------------------------------------------------------
# 纯 urllib API 调用
# ---------------------------------------------------------------------------
def call_chat_api(
    *,
    api_key: str,
    base_url: str,
    model: str,
    messages: list[dict],
    max_tokens: int = 12000,
    temperature: float = 0.2,
    timeout: int = 900,
) -> str:
    url = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }
    body = json.dumps(payload).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
        "Connection": "close",
    }

    last_error: Exception | None = None
    for attempt in range(4):
        try:
            request = urllib.request.Request(url, data=body, headers=headers, method="POST")
            with urllib.request.urlopen(request, timeout=timeout) as response:
                response_text = response.read().decode("utf-8")
            response_data = json.loads(response_text)
            if "error" in response_data:
                raise RuntimeError(f"API error payload: {response_data['error']}")

            message = response_data["choices"][0]["message"]
            content = (message.get("content") or "").strip()
            if content:
                return content
            reasoning = (message.get("reasoning_content") or "").strip()
            if reasoning:
                return reasoning
            finish = response_data["choices"][0].get("finish_reason", "")
            raise RuntimeError(f"API returned empty content (finish_reason={finish})")
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            if attempt >= 3:
                break
            time.sleep(min(2**attempt, 8))

    raise RuntimeError(f"API request failed: {last_error}")


def _find_json_block(text: str) -> str | None:
    fence = re.search(r"```(?:json)?\s*\n(.*?)```", text, flags=re.DOTALL)
    if fence:
        return fence.group(1).strip()
    first = text.find("{")
    last = text.rfind("}")
    if first != -1 and last > first:
        return text[first : last + 1].strip()
    return None


def _strip_markdown_fence(text: str) -> str:
    text = text.strip()
    fence = re.match(r"^```(?:markdown|md)?\s*\n(.*)\n```\s*$", text, flags=re.DOTALL)
    if fence:
        return fence.group(1).strip()
    return text


def call_chat_api_json(
    *,
    api_key: str,
    base_url: str,
    model: str,
    messages: list[dict],
    max_tokens: int,
    temperature: float,
    validator=None,
    retry_template: str | None = None,
    max_schema_retries: int = 2,
) -> dict:
    current_messages = list(messages)
    last_error: str = ""
    last_response: dict | None = None

    for attempt in range(max_schema_retries + 1):
        content = call_chat_api(
            api_key=api_key,
            base_url=base_url,
            model=model,
            messages=current_messages,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        json_text = _find_json_block(content)
        if json_text is None:
            last_error = f"未找到 JSON 块: {content[:300]}"
            current_messages = [
                *current_messages,
                {"role": "assistant", "content": content},
                {"role": "user", "content": f"请只返回一个合法 JSON 对象。错误：{last_error}"},
            ]
            continue
        try:
            response = json.loads(json_text)
            if not isinstance(response, dict):
                raise ValueError("JSON 顶层必须是对象")
            last_response = response
            if validator is not None:
                validator(response)
            return response
        except (json.JSONDecodeError, ValueError, RuntimeError) as exc:
            last_error = str(exc)
            if attempt >= max_schema_retries:
                raise
            current_messages = [
                *current_messages,
                {"role": "assistant", "content": content},
                {"role": "user", "content": (retry_template or "请重新返回合法 JSON。").format(error_message=last_error)},
            ]

    raise RuntimeError(f"API JSON 调用最终失败: {last_error}")


# ---------------------------------------------------------------------------
# single-pass 评估逻辑（复刻 single_pass_core 的 prompt 与流程）
# ---------------------------------------------------------------------------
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


def _require_object_field(response: dict, field_name: str) -> dict:
    value = response.get(field_name)
    if not isinstance(value, dict):
        raise RuntimeError(f"LLM response missing object field: {field_name}")
    return value


def _require_non_empty_text_field(response: dict, field_name: str) -> str:
    value = str(response.get(field_name, "")).strip()
    if not value:
        raise RuntimeError(f"LLM response missing non-empty field: {field_name}")
    return value


def build_single_pass_user_prompt(
    *,
    problem_analysis_text: str,
    rubric_text: str,
    solution_report_text: str,
    branch_id: str,
    branch_family: str,
    problem_id: str | None = None,
    report_target_name: str = "solution_report.md",
) -> str:
    payload = {
        "task": "Refine the current rubric and evaluate the current solution in one pass.",
        "problem_id": problem_id,
        "branch_context": {
            "branch_id": branch_id,
            "branch_family": branch_family,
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
            f"The feedback_md must be directly usable as a solver prompt for revising {report_target_name}.",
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
            f"End feedback_md with one final line that directly instructs the solver to revise {report_target_name} accordingly.",
            "When criticizing the solution, be specific about what evidence is missing, weak, inconsistent, or suspicious.",
            "If the solution has a notable flaw such as over-claiming, unjustified assumptions, or weak support for a result, the score must reflect it.",
            "Do not quote long passages. Summarize evidence briefly.",
            "Write evaluation_md in Chinese.",
            "The refined_rubric JSON may be in English or Chinese, but be precise and branch-general.",
        ],
        "context": {
            "problem_analysis_md": problem_analysis_text,
            "current_rubric_json": rubric_text,
            "solution_report_md": solution_report_text,
        },
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def run_single_pass_api(
    *,
    problem_analysis_text: str,
    rubric_text: str,
    solution_report_text: str,
    branch_id: str,
    branch_family: str,
    problem_id: str | None,
    api_args: argparse.Namespace,
) -> dict:
    user_prompt = build_single_pass_user_prompt(
        problem_analysis_text=problem_analysis_text,
        rubric_text=rubric_text,
        solution_report_text=solution_report_text,
        branch_id=branch_id,
        branch_family=branch_family,
        problem_id=problem_id,
    )
    initial_messages = [
        {"role": "system", "content": DEFAULT_SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
        {"role": "user", "content": EVALUATION_FEEDBACK_PHASE_PROMPT},
    ]

    ef_response = call_chat_api_json(
        api_key=api_args.api_key,
        base_url=api_args.base_url,
        model=api_args.model,
        messages=initial_messages,
        max_tokens=api_args.max_tokens,
        temperature=0.2,
        validator=lambda resp: (
            _require_non_empty_text_field(resp, "evaluation_md"),
            _require_non_empty_text_field(resp, "feedback_md"),
        ),
        retry_template=EVALUATION_FEEDBACK_RETRY_TEMPLATE,
    )
    evaluation_md = ef_response["evaluation_md"]
    feedback_md = ef_response["feedback_md"]

    rubric_messages = [
        *initial_messages,
        {"role": "assistant", "content": json.dumps(ef_response, ensure_ascii=False)},
        {"role": "user", "content": REFINED_RUBRIC_PHASE_PROMPT},
    ]
    rr_response = call_chat_api_json(
        api_key=api_args.api_key,
        base_url=api_args.base_url,
        model=api_args.model,
        messages=rubric_messages,
        max_tokens=api_args.max_tokens,
        temperature=0.3,
        validator=lambda resp: _require_object_field(resp, "refined_rubric"),
        retry_template=REFINED_RUBRIC_RETRY_TEMPLATE,
    )
    refined_rubric = rr_response["refined_rubric"]

    return {
        "refined_rubric": refined_rubric,
        "evaluation_md": evaluation_md,
        "feedback_md": feedback_md,
    }


# ---------------------------------------------------------------------------
# solver API：根据 prompt 生成/修订 solution_report.md
# ---------------------------------------------------------------------------
def run_solver_api(
    *,
    solver_prompt_text: str,
    problem_analysis_text: str,
    report_target: Path,
    api_args: argparse.Namespace,
) -> str:
    system_prompt = (
        "你是一个求解运筹优化数学建模题目的专家。你只能根据题目目录、数据文件、"
        "题目分析以及我给你的要求来工作。你的任务是生成/修订一份完整的解题报告 "
        "solution_report.md（Markdown），内容应包含：问题重述、假设、变量与模型、"
        "推导、求解策略、结果结构、验证与局限性。不要生成论文，不要输出代码块包裹整个报告。"
        "直接输出 Markdown 全文。"
    )
    user_prompt = (
        f"共享题目分析：\n{problem_analysis_text}\n\n"
        f"本次 solver prompt：\n--- BEGIN SOLVER PROMPT ---\n{solver_prompt_text}\n--- END SOLVER PROMPT ---\n\n"
        "请现在输出完整的 solution_report.md 内容（Markdown 全文）。"
    )
    print(f"    [solver:{report_target.parent.name}] calling {api_args.model} ...")
    content = call_chat_api(
        api_key=api_args.api_key,
        base_url=api_args.base_url,
        model=api_args.model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=api_args.max_tokens,
        temperature=0.2,
    )
    content = _strip_markdown_fence(content)
    report_target.parent.mkdir(parents=True, exist_ok=True)
    report_target.write_text(content + "\n", encoding="utf-8")
    return content


# ---------------------------------------------------------------------------
# final rubric 融合
# ---------------------------------------------------------------------------
def fuse_final_rubric(*, branch_rubrics: list[dict], problem_analysis_text: str, api_args: argparse.Namespace) -> dict:
    system_prompt = (
        "你是数学建模评估 rubric 融合专家。请把多个 branch 的 refined rubric 融合为一个 final rubric。"
        "要求：保留最能区分正确/错误、推理有效/无效的跨分支标准；4 到 6 个维度，6 到 10 个准则；"
        "每个准则有 full_score 与 scoring_guidance；维度权重非负且和为 1.0；不要绑定单一算法；"
        "JSON 字符串中不要使用 ASCII 双引号。只返回 JSON 对象。"
    )
    user_prompt = (
        f"题目分析：\n{problem_analysis_text[:6000]}\n\n"
        f"各分支 refined rubrics：\n{json.dumps(branch_rubrics, ensure_ascii=False, indent=2)}\n\n"
        "请输出最终融合 rubric JSON，结构为 Rubric schema（rubric_id, dimensions, hard_constraints, provenance）。"
    )
    payload = call_chat_api_json(
        api_key=api_args.api_key,
        base_url=api_args.base_url,
        model=api_args.model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=api_args.max_tokens,
        temperature=0.2,
    )
    payload.setdefault("rubric_id", "CUMCM2026D_final_rubric_v1")
    payload.setdefault("hard_constraints", [])
    payload.setdefault("provenance", {"source": "solution_rubric_coevolve_api", "version": 1})
    dims = payload.get("dimensions", [])
    total = sum(float(d.get("weight", 0.0)) for d in dims)
    if total > 0:
        for d in dims:
            d["weight"] = round(float(d.get("weight", 0.0)) / total, 6)
    else:
        for i, d in enumerate(dims):
            d["weight"] = 1.0 / max(len(dims), 1)
    return payload


# ---------------------------------------------------------------------------
# 多线程并行（参考 src/common_codes/multithreading.py 的 ProcessingThread）
# ---------------------------------------------------------------------------
class ProcessingThread(threading.Thread):
    """消费者线程：从 task_queue 取 (ind, sample)，执行 process_func(*sample)。

    参考 src/common_codes/multithreading.py 的 ProcessingThread(threading.Thread)。
    """

    def __init__(self, task_queue: Queue, process_func, results: dict, timeout: int = 900, max_retries: int = 1):
        super().__init__()
        self.task_queue = task_queue
        self.process_func = process_func
        self.results = results
        self.timeout = timeout
        self.max_retries = max_retries
        self.lock = threading.Lock()

    def run(self) -> None:
        while True:
            task = self.task_queue.get()
            if task is None:  # 终止信号
                self.task_queue.task_done()
                break

            ind, sample = task
            item_start_time = time.time()
            for attempt in range(self.max_retries):
                try:
                    result = self.process_func(*sample)
                    with self.lock:
                        self.results[ind] = result
                    break
                except Exception as exc:  # noqa: BLE001
                    if attempt == self.max_retries - 1:
                        with self.lock:
                            self.results[ind] = None
                        print(f"Item[{ind}] failed after {self.max_retries} attempts: {exc}", file=sys.stderr)
                    time.sleep(2**attempt)
            item_end_time = time.time()
            with self.lock:
                print(f"Item[{ind}] processed, cost: {item_end_time - item_start_time:.2f}s")
            self.task_queue.task_done()


def run_parallel(samples: list[tuple], *, process_func, thread_num: int, max_retries: int = 1, desc: str = "") -> dict:
    """并行执行 samples。每个 sample 是 tuple，process_func(*sample) 返回结果。

    返回值 key 为 sample 的下标（与 multithreading_exe 一致）。
    """
    if not samples:
        return {}
    num_threads = max(1, min(thread_num, len(samples)))
    results: dict = {}
    print(f"Start parallel: {desc}, samples={len(samples)}, threads={num_threads}")
    start_time = time.time()

    task_queue: Queue = Queue(maxsize=num_threads * 2)
    threads = [
        ProcessingThread(task_queue=task_queue, process_func=process_func, results=results, max_retries=max_retries)
        for _ in range(num_threads)
    ]
    for t in threads:
        t.start()

    for ind, sample in enumerate(samples):
        results[ind] = None
        task_queue.put((ind, sample))
    for _ in range(num_threads):
        task_queue.put(None)

    task_queue.join()
    for t in threads:
        t.join()

    total_time = time.time() - start_time
    if desc:
        print(f"{desc} completed! Total time: {total_time:.2f}s, Items: {len(samples)}")
    return results


# ---------------------------------------------------------------------------
# branch 状态与单轮处理
# ---------------------------------------------------------------------------
def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass
class BranchState:
    branch_id: str
    branch_family: str
    prompt_file: Path
    rubric_file: Path
    branch_root: Path
    report_path: Path
    prompt_text: str
    rubric: dict
    rounds_completed: int = 0
    stop_reason: str | None = None
    failed: bool = False
    last_report_hash: str | None = None
    transcript_lines: list[str] = field(default_factory=list)


@dataclass
class BranchRoundSpec:
    round_index: int
    branch_id: str
    branch_family: str
    prompt_text: str
    rubric: dict
    branch_root: Path
    report_path: Path
    problem_id: str | None


@dataclass
class BranchRoundResult:
    branch_id: str
    refined_rubric: dict | None = None
    evaluation_md: str | None = None
    feedback_md: str | None = None
    report_hash: str | None = None
    stop_reason: str | None = None
    error: str | None = None


def process_branch_round(spec: BranchRoundSpec, problem_analysis_text: str, api_args: argparse.Namespace) -> BranchRoundResult:
    """单个分支的一轮 co-evolve：solver API 修订报告 → single-pass API 评估并细化 rubric。"""
    branch_id = spec.branch_id
    round_root = spec.branch_root / f"round_{spec.round_index:02d}"
    round_root.mkdir(parents=True, exist_ok=True)
    solver_prompt_path = spec.branch_root / "current_solver_prompt.md"
    solver_prompt_path.write_text(spec.prompt_text, encoding="utf-8")

    report_before = _sha256_text(spec.report_path.read_text(encoding="utf-8")) if spec.report_path.exists() else None

    # 1) solver
    run_solver_api(
        solver_prompt_text=spec.prompt_text,
        problem_analysis_text=problem_analysis_text,
        report_target=spec.report_path,
        api_args=api_args,
    )
    report_after = _sha256_text(spec.report_path.read_text(encoding="utf-8"))

    # 2) single-pass evaluation + refined rubric
    result = run_single_pass_api(
        problem_analysis_text=problem_analysis_text,
        rubric_text=json.dumps(spec.rubric, ensure_ascii=False, indent=2),
        solution_report_text=spec.report_path.read_text(encoding="utf-8"),
        branch_id=branch_id,
        branch_family=spec.branch_family,
        problem_id=spec.problem_id,
        api_args=api_args,
    )

    refined_rubric = result["refined_rubric"]
    refined_rubric.setdefault("rubric_id", f"{branch_id}_refined_rubric_v{spec.round_index}")
    refined_rubric.setdefault("hard_constraints", [])
    refined_rubric.setdefault("provenance", {"source": "solution_rubric_coevolve_api", "version": spec.round_index})

    artifacts_dir = round_root / "artifacts"
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    (artifacts_dir / "refined_rubric.json").write_text(
        json.dumps(refined_rubric, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (artifacts_dir / "evaluation.md").write_text(result["evaluation_md"] + "\n", encoding="utf-8")
    (artifacts_dir / "feedback.md").write_text(result["feedback_md"] + "\n", encoding="utf-8")
    (artifacts_dir / "input_rubric.json").write_text(
        json.dumps(spec.rubric, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    stop_reason = "unchanged_report" if (report_before is not None and report_before == report_after) else None
    return BranchRoundResult(
        branch_id=branch_id,
        refined_rubric=refined_rubric,
        evaluation_md=result["evaluation_md"],
        feedback_md=result["feedback_md"],
        report_hash=report_after,
        stop_reason=stop_reason,
    )


def execute_round_parallel(
    *,
    round_index: int,
    states: list[BranchState],
    problem_analysis_text: str,
    problem_id: str | None,
    api_args: argparse.Namespace,
    thread_num: int,
    process_func=None,
) -> dict:
    """并行执行一个 round 内的所有 active branches。"""
    if process_func is None:
        process_func = process_branch_round

    samples: list[tuple] = []
    for state in states:
        spec = BranchRoundSpec(
            round_index=round_index,
            branch_id=state.branch_id,
            branch_family=state.branch_family,
            prompt_text=state.prompt_text,
            rubric=state.rubric,
            branch_root=state.branch_root,
            report_path=state.report_path,
            problem_id=problem_id,
        )
        samples.append((spec, problem_analysis_text, api_args))

    raw_results = run_parallel(
        samples,
        process_func=process_func,
        thread_num=thread_num,
        max_retries=1,
        desc=f"Round {round_index}",
    )
    # raw_results 的 key 是 samples 下标；按 states 顺序映射到 branch_id
    results_by_branch: dict[str, BranchRoundResult | None] = {}
    for ind, state in enumerate(states):
        results_by_branch[state.branch_id] = raw_results.get(ind)
    return results_by_branch


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(description="纯 Python 版 Solution-Rubric Co-Evolve（多线程并行分支）")
    parser.add_argument("--problem-analysis", default="runs/problem_analysis_prompts/CUMCM2026D/problem_analysis.md")
    parser.add_argument("--prompts-dir", default="runs/problem_analysis_prompts/CUMCM2026D/solution_directions/prompts")
    parser.add_argument("--rubrics-dir", default="runs/problem_analysis_prompts/CUMCM2026D/solution_directions/rubrics")
    parser.add_argument("--output-root", default="runs/rubric_coevolve/CUMCM2026D")
    parser.add_argument("--max-rounds", type=int, default=3)
    parser.add_argument("--problem-id", default="CUMCM2026D")
    parser.add_argument("--threads", type=int, default=0, help="每轮并行线程数；0 表示自动（min(6, active_branches)）")
    parser.add_argument("--api-key", default=None)
    parser.add_argument("--base-url", default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--llm-config", default=None, help="缺省为 ./private/llm_config.json")
    parser.add_argument("--llm-profile", default="deepseek_reasoner")
    parser.add_argument("--max-tokens", type=int, default=12000)
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--resume", action="store_true", help="跳过已存在 final refined rubric 的分支，只跑剩余分支")
    args = parser.parse_args()

    llm = load_llm_profile(args.llm_config, args.llm_profile)
    args.api_key = args.api_key or llm["api_key"]
    args.base_url = args.base_url or llm["base_url"]
    args.model = args.model or llm["model"]

    analysis_path = Path(args.problem_analysis).resolve()
    prompts_path = Path(args.prompts_dir).resolve()
    rubrics_path = Path(args.rubrics_dir).resolve()
    output_root = Path(args.output_root).resolve()

    if not analysis_path.exists():
        print(f"[error] problem analysis 不存在: {analysis_path}", file=sys.stderr)
        return 1
    if not prompts_path.exists():
        print(f"[error] prompts 目录不存在: {prompts_path}", file=sys.stderr)
        return 1
    if not rubrics_path.exists():
        print(f"[error] rubrics 目录不存在: {rubrics_path}", file=sys.stderr)
        return 1

    if output_root.exists() and not args.resume:
        shutil.rmtree(output_root)
    output_root.mkdir(parents=True, exist_ok=True)

    problem_analysis_text = analysis_path.read_text(encoding="utf-8")
    prompt_files = sorted(prompts_path.glob("*.md"))
    if not prompt_files:
        print(f"[error] prompts 目录下没有 .md 文件: {prompts_path}", file=sys.stderr)
        return 1

    # 构建 branch states
    states: list[BranchState] = []
    skipped_branch_rubrics: list[dict] = []
    run_manifest_entries: list[dict] = []

    for prompt_file in prompt_files:
        branch_stem = prompt_file.stem
        prompt_text = prompt_file.read_text(encoding="utf-8")
        branch_id_match = re.match(r"\d+_(.+)", branch_stem)
        branch_id = branch_id_match.group(1) if branch_id_match else branch_stem
        branch_family = "general"
        m = re.search(r"方法家族[：:]\s*(.+)", prompt_text)
        if m:
            branch_family = m.group(1).strip()

        rubric_file = rubrics_path / f"{branch_id}.json"
        if not rubric_file.exists():
            print(f"[warn] 未找到初始 rubric，跳过 {branch_id}: {rubric_file}", file=sys.stderr)
            continue
        rubric = json.loads(rubric_file.read_text(encoding="utf-8"))

        branch_root = output_root / "branches" / branch_id
        final_rubric_path = branch_root / "final" / "refined_rubric.json"

        if args.resume and final_rubric_path.exists():
            try:
                existing = json.loads(final_rubric_path.read_text(encoding="utf-8"))
                if isinstance(existing, dict) and existing:
                    skipped_branch_rubrics.append(existing)
                    run_manifest_entries.append(
                        {
                            "branch_id": branch_id,
                            "branch_family": branch_family,
                            "stop_reason": "resumed_existing_final",
                            "rounds_completed": "existing",
                            "final_rubric_path": str(final_rubric_path),
                            "transcript_path": str(branch_root / "transcript.md"),
                        }
                    )
                    print(f"[skip] resume 已存在 final rubric: {branch_id}")
                    continue
            except Exception as exc:  # noqa: BLE001
                print(f"[warn] 已存在 final rubric 读取失败，重新运行: {exc}", file=sys.stderr)

        branch_root.mkdir(parents=True, exist_ok=True)
        state = BranchState(
            branch_id=branch_id,
            branch_family=branch_family,
            prompt_file=prompt_file,
            rubric_file=rubric_file,
            branch_root=branch_root,
            report_path=branch_root / "solution_report.md",
            prompt_text=prompt_text,
            rubric=rubric,
            transcript_lines=[
                f"# {branch_id}",
                "",
                f"- prompt_file: `{prompt_file}`",
                f"- initial_rubric: `{rubric_file}`",
                "",
            ],
        )
        states.append(state)

    if not states:
        print("[error] 没有可运行的 branch", file=sys.stderr)
        return 1

    thread_num = args.threads or min(6, len(states))
    active_states = list(states)

    # 多 round 顺序执行；每个 round 内并行分支
    for round_index in range(1, args.max_rounds + 1):
        if not active_states:
            break

        results_by_branch = execute_round_parallel(
            round_index=round_index,
            states=active_states,
            problem_analysis_text=problem_analysis_text,
            problem_id=args.problem_id,
            api_args=args,
            thread_num=thread_num,
        )

        next_active: list[BranchState] = []
        for state in active_states:
            result = results_by_branch.get(state.branch_id)
            if result is None:
                state.failed = True
                state.stop_reason = "round_failed"
                state.transcript_lines.extend(
                    [
                        f"## round_{round_index:02d}",
                        "",
                        "- failed: no result from worker",
                        "",
                    ]
                )
                continue
            if result.error:
                state.failed = True
                state.stop_reason = result.error
                state.transcript_lines.extend(
                    [
                        f"## round_{round_index:02d}",
                        "",
                        f"- failed: {result.error}",
                        "",
                    ]
                )
                continue

            round_root = state.branch_root / f"round_{round_index:02d}"
            (round_root / "round_summary.json").write_text(
                json.dumps(
                    {
                        "round_index": round_index,
                        "branch_id": state.branch_id,
                        "report_sha256": result.report_hash,
                        "refined_rubric_path": str(round_root / "artifacts" / "refined_rubric.json"),
                        "stop_reason": result.stop_reason or "continuing",
                    },
                    ensure_ascii=False,
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )

            state.rounds_completed = round_index
            state.rubric = result.refined_rubric or state.rubric
            state.prompt_text = result.feedback_md or state.prompt_text
            state.last_report_hash = result.report_hash
            state.transcript_lines.extend(
                [
                    f"## round_{round_index:02d}",
                    "",
                    f"- solver_prompt: `{state.branch_root / 'current_solver_prompt.md'}`",
                    f"- solution_report: `{state.report_path}`",
                    f"- evaluation: `{round_root / 'artifacts' / 'evaluation.md'}`",
                    f"- feedback: `{round_root / 'artifacts' / 'feedback.md'}`",
                    f"- refined_rubric: `{round_root / 'artifacts' / 'refined_rubric.json'}`",
                    "",
                ]
            )

            if result.stop_reason == "unchanged_report":
                state.stop_reason = "unchanged_report"
            else:
                next_active.append(state)

        active_states = next_active

    # 写 final 与 transcript
    branch_final_rubrics = list(skipped_branch_rubrics)
    for state in states:
        final_dir = state.branch_root / "final"
        final_dir.mkdir(parents=True, exist_ok=True)
        final_rubric_path = final_dir / "refined_rubric.json"
        if state.rounds_completed > 0:
            final_rubric_path.write_text(json.dumps(state.rubric, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            (final_dir / "feedback.md").write_text(state.prompt_text + "\n", encoding="utf-8")
            if state.report_path.exists():
                shutil.copy2(state.report_path, final_dir / "solution_report.md")
            branch_final_rubrics.append(state.rubric)
            state.transcript_lines.extend(
                [
                    f"## final",
                    "",
                    f"- stop_reason: {state.stop_reason}",
                    f"- rounds_completed: {state.rounds_completed}",
                    f"- final_rubric: `{final_rubric_path}`",
                    "",
                ]
            )
        else:
            state.transcript_lines.extend(
                [
                    f"## final",
                    "",
                    f"- stop_reason: {state.stop_reason or 'no_rounds_completed'}",
                    f"- rounds_completed: {state.rounds_completed}",
                    "",
                ]
            )
        (state.branch_root / "transcript.md").write_text("\n".join(state.transcript_lines) + "\n", encoding="utf-8")
        run_manifest_entries.append(
            {
                "branch_id": state.branch_id,
                "branch_family": state.branch_family,
                "stop_reason": state.stop_reason,
                "rounds_completed": state.rounds_completed,
                "final_rubric_path": str(final_rubric_path),
                "transcript_path": str(state.branch_root / "transcript.md"),
            }
        )

    # 融合最终 rubric
    final_root = output_root / "final"
    final_root.mkdir(parents=True, exist_ok=True)
    if branch_final_rubrics:
        print(f"[api] fusing final rubric from {len(branch_final_rubrics)} branch rubrics ...")
        try:
            fused = fuse_final_rubric(
                branch_rubrics=branch_final_rubrics,
                problem_analysis_text=problem_analysis_text,
                api_args=args,
            )
        except Exception as exc:  # noqa: BLE001
            print(f"[warn] final fusion failed, falling back to first branch rubric: {exc}", file=sys.stderr)
            fused = branch_final_rubrics[0]
        (final_root / "final_rubric.json").write_text(
            json.dumps(fused, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        (final_root / "branch_final_rubrics.json").write_text(
            json.dumps(branch_final_rubrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    else:
        print("[warn] 没有任何 branch 完成 co-evolve，未生成 final rubric", file=sys.stderr)

    run_manifest = {
        "problem_id": args.problem_id,
        "problem_analysis_path": str(analysis_path),
        "prompts_dir": str(prompts_path),
        "rubrics_dir": str(rubrics_path),
        "output_root": str(output_root),
        "max_rounds": args.max_rounds,
        "threads_per_round": thread_num,
        "branches": run_manifest_entries,
        "final_rubric_path": str(final_root / "final_rubric.json") if branch_final_rubrics else None,
    }
    (output_root / "run_manifest.json").write_text(
        json.dumps(run_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"[done] output: {output_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
