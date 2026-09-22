#!/usr/bin/env python3
"""纯 Python 版 Branch Rubric Bootstrap（不依赖 Claude Code / Codex / Hermes 等任何产品）。

复刻 rubric_workflow.workflow.branch_rubric + services.branch_rubric 的行为：
  - 读取 solution_directions/prompts/*.md 的每个 solver 方向 prompt
  - 提取 branch 上下文（branch_id / label / method_family / rationale）
  - 调用 OpenAI 兼容 API 为每个方向生成一个初始 coarse rubric
  - 写入 rubrics/*.json、rubric_overview/*.md、branch_rubric_manifest.json、branch_rubric_overview.md

默认输出目录为 prompts 目录的父目录（即 problem analysis run root）。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from llm_config_loader import load_llm_profile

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


def _build_user_prompt(prompt_context: PromptBranchContext, prompt_text: str, problem_analysis_text: str) -> str:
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


def _normalize_payload(payload: dict, prompt_context: PromptBranchContext) -> dict:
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


def _validate_rubric_payload(payload: dict) -> None:
    dimensions = payload.get("dimensions")
    if not isinstance(dimensions, list) or not dimensions:
        raise ValueError("缺少非空 dimensions 字段")
    for d in dimensions:
        if not isinstance(d, dict):
            raise ValueError("dimensions 中存在非对象元素")
        if not isinstance(d.get("name"), str) or not d["name"].strip():
            raise ValueError("dimension 缺少 name")
        if not isinstance(d.get("criteria"), list) or not d["criteria"]:
            raise ValueError(f"dimension {d.get('name')} 缺少非空 criteria 列表")


def _normalize_weights(rubric: dict) -> dict:
    dimensions = rubric.get("dimensions", [])
    total = sum(float(d.get("weight", 0.0)) for d in dimensions)
    if total <= 0:
        uniform = 1.0 / max(len(dimensions), 1)
        for dimension in dimensions:
            dimension["weight"] = uniform
        return rubric
    for dimension in dimensions:
        dimension["weight"] = round(float(dimension.get("weight", 0.0)) / total, 6)
    return rubric


def _rubric_markdown_summary(rubric: dict, context: PromptBranchContext) -> str:
    lines = [
        f"# {context.branch_label}",
        "",
        f"- `branch_id`: `{context.branch_id}`",
        f"- `rubric_id`: `{rubric['rubric_id']}`",
        f"- `method_family`: `{context.method_family}`",
        f"- `source_prompt`: `{context.prompt_path}`",
        "",
    ]
    for dimension in rubric["dimensions"]:
        lines.extend([f"## {dimension['dimension_id']} {dimension['name']}", "", f"- weight: {dimension['weight']}", ""])
        for criterion in dimension.get("criteria", []):
            lines.extend(
                [
                    f"### {criterion['criterion_id']} {criterion['name']}",
                    "",
                    criterion.get("description", ""),
                    "",
                    f"- full_score: {criterion.get('full_score')}",
                    f"- scoring_guidance: {criterion.get('scoring_guidance') or 'None'}",
                    f"- required_evidence: {', '.join(criterion.get('required_evidence', [])) or 'None'}",
                    f"- acceptable_variants: {', '.join(criterion.get('acceptable_variants', [])) or 'None'}",
                    f"- failure_modes: {', '.join(criterion.get('failure_modes', [])) or 'None'}",
                    "",
                ]
            )
    return "\n".join(lines).strip() + "\n"


# ---------------------------------------------------------------------------
# 纯 urllib API 调用（OpenAI 兼容）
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


def _call_json(
    *,
    api_key: str,
    base_url: str,
    model: str,
    messages: list[dict],
    max_tokens: int,
    temperature: float,
    validator=None,
    max_retry: int = 3,
) -> dict:
    current_messages = list(messages)
    last_error: str = ""
    for attempt in range(max_retry + 1):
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
                {"role": "user", "content": f"你的上一次回复没有包含合法 JSON。请只返回一个 JSON 对象。错误：{last_error}"},
            ]
            continue
        try:
            payload = json.loads(json_text)
            if not isinstance(payload, dict):
                raise ValueError("JSON 顶层必须是对象")
            if validator is not None:
                validator(payload)
            return payload
        except (json.JSONDecodeError, ValueError, RuntimeError) as exc:
            last_error = str(exc)
            if attempt >= max_retry:
                break
            current_messages = [
                *current_messages,
                {"role": "assistant", "content": content},
                {"role": "user", "content": f"你的 JSON 不合法或结构不完整（{exc}）。请重新只返回一个合法 JSON 对象，并确保包含必需字段。"},
            ]
            continue
    raise RuntimeError(f"API JSON 调用最终失败（重试 {max_retry} 次）: {last_error}")


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(description="纯 Python 版 branch rubric bootstrap")
    parser.add_argument("--prompts-dir", required=True, help="solution_directions/prompts 目录")
    parser.add_argument("--problem-analysis", default=None, help="缺省自动定位 problem_analysis.md")
    parser.add_argument("--output-root", default=None, help="缺省为 prompts 目录的父目录")
    parser.add_argument("--api-key", default=None)
    parser.add_argument("--base-url", default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--llm-config", default=None, help="缺省为 ./private/llm_config.json")
    parser.add_argument("--llm-profile", default="deepseek_reasoner")
    parser.add_argument("--max-tokens", type=int, default=12000)
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--skip-existing", action="store_true", help="已存在且结构合法的 rubric 直接跳过")
    parser.add_argument("--max-retry", type=int, default=3)
    args = parser.parse_args()

    llm = load_llm_profile(args.llm_config, args.llm_profile)
    args.api_key = args.api_key or llm["api_key"]
    args.base_url = args.base_url or llm["base_url"]
    args.model = args.model or llm["model"]

    prompts_path = Path(args.prompts_dir).resolve()
    if not prompts_path.exists():
        print(f"[error] prompts 目录不存在: {prompts_path}", file=sys.stderr)
        return 1

    if args.problem_analysis:
        analysis_path = Path(args.problem_analysis).resolve()
    else:
        analysis_path = Path("runs") / "problem_analysis_prompts" / prompts_path.parent.name / "problem_analysis.md"
        analysis_path = analysis_path.resolve()
    if not analysis_path.exists():
        print(f"[error] problem_analysis 不存在: {analysis_path}", file=sys.stderr)
        return 1

    run_root = Path(args.output_root).resolve() if args.output_root else prompts_path.parent
    rubrics_dir = run_root / "rubrics"
    overview_dir = run_root / "rubric_overview"
    rubrics_dir.mkdir(parents=True, exist_ok=True)
    overview_dir.mkdir(parents=True, exist_ok=True)

    problem_analysis_text = analysis_path.read_text(encoding="utf-8")
    prompt_files = sorted(prompts_path.glob("*.md"))
    if not prompt_files:
        print(f"[error] prompts 目录下没有 .md 文件: {prompts_path}", file=sys.stderr)
        return 1

    generated: list[dict] = []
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
        rubric_json_path = rubrics_dir / f"{context.branch_id}.json"
        rubric_md_path = overview_dir / f"{context.branch_id}.md"

        # 幂等重跑：已存在且结构合法的 rubric 直接跳过
        if args.skip_existing and rubric_json_path.exists():
            try:
                existing = json.loads(rubric_json_path.read_text(encoding="utf-8"))
                _validate_rubric_payload(_normalize_payload(existing, context))
                print(f"[skip] 已存在合法 rubric，跳过 {context.branch_id}")
                generated.append(
                    {
                        "branch_id": context.branch_id,
                        "branch_label": context.branch_label,
                        "method_family": context.method_family,
                        "prompt_path": str(prompt_path),
                        "rubric_path": str(rubric_json_path),
                        "overview_path": str(rubric_md_path),
                        "generation_mode": "skipped_existing",
                    }
                )
                overview_lines.extend(
                    [
                        f"## {context.branch_label}",
                        "",
                        f"- `branch_id`: `{context.branch_id}`",
                        f"- `rubric_path`: `{rubric_json_path}`",
                        f"- `overview_path`: `{rubric_md_path}`",
                        f"- `generation_mode`: skipped_existing",
                        "",
                    ]
                )
                continue
            except Exception as exc:  # noqa: BLE001
                print(f"[warn] 已存在 rubric 校验失败，重新生成: {exc}", file=sys.stderr)

        print(f"[api] generating rubric for {context.branch_id} ...")

        try:
            payload = _call_json(
                api_key=args.api_key,
                base_url=args.base_url,
                model=args.model,
                messages=[
                    {"role": "system", "content": DEFAULT_RUBRIC_SYSTEM_PROMPT},
                    {"role": "user", "content": _build_user_prompt(context, prompt_text, problem_analysis_text)},
                ],
                max_tokens=args.max_tokens,
                temperature=args.temperature,
                validator=lambda p: _validate_rubric_payload(_normalize_payload(p, context)),
                max_retry=args.max_retry,
            )
        except RuntimeError as exc:
            print(f"[fail] {context.branch_id}: {exc}", file=sys.stderr)
            generated.append(
                {
                    "branch_id": context.branch_id,
                    "branch_label": context.branch_label,
                    "method_family": context.method_family,
                    "prompt_path": str(prompt_path),
                    "rubric_path": None,
                    "overview_path": None,
                    "generation_mode": "failed",
                    "error": str(exc),
                }
            )
            overview_lines.extend(
                [
                    f"## {context.branch_label}",
                    "",
                    f"- `branch_id`: `{context.branch_id}`",
                    f"- `generation_mode`: failed",
                    f"- `error`: {exc}",
                    "",
                ]
            )
            continue

        payload = _normalize_payload(payload, context)
        payload = _normalize_weights(payload)

        # 用 pydantic schema 做最终校验（若 rubric_workflow 可用）
        try:
            from rubric_workflow.schemas import Rubric  # type: ignore

            validated = Rubric.model_validate(payload)
            payload = validated.model_dump(mode="json")
        except Exception as exc:  # noqa: BLE001
            print(f"[warn] Rubric schema validation failed, using raw payload: {exc}", file=sys.stderr)

        rubric_json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        rubric_md_path.write_text(_rubric_markdown_summary(payload, context), encoding="utf-8")

        generated.append(
            {
                "branch_id": context.branch_id,
                "branch_label": context.branch_label,
                "method_family": context.method_family,
                "prompt_path": str(prompt_path),
                "rubric_path": str(rubric_json_path),
                "overview_path": str(rubric_md_path),
                "generation_mode": "llm",
            }
        )
        overview_lines.extend(
            [
                f"## {context.branch_label}",
                "",
                f"- `branch_id`: `{context.branch_id}`",
                f"- `rubric_path`: `{rubric_json_path}`",
                f"- `overview_path`: `{rubric_md_path}`",
                f"- `generation_mode`: llm",
                "",
            ]
        )
        print(f"[ok] {rubric_json_path}")

    manifest = {
        "prompts_dir": str(prompts_path),
        "problem_analysis_path": str(analysis_path),
        "output_root": str(run_root),
        "entries": generated,
    }
    (run_root / "branch_rubric_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (run_root / "branch_rubric_overview.md").write_text("\n".join(overview_lines).strip() + "\n", encoding="utf-8")
    print(f"[ok] manifest: {run_root / 'branch_rubric_manifest.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
