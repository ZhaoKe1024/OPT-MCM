#!/usr/bin/env python3
"""纯 Python 版 final rubric 融合器。

读取 Solution-Rubric Co-Evolve 产出的各 branch final refined rubric，
调用 OpenAI 兼容 API 融合为一个综合 final rubric。

用法:
  python scripts/fuse_final_rubric_api.py \
    --branch-rubrics-dir runs/rubric_coevolve/CUMCM2026D/branches \
    --problem-analysis runs/problem_analysis_prompts/CUMCM2026D/problem_analysis.md \
    --output-root runs/rubric_coevolve/CUMCM2026D/final
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from llm_config_loader import load_llm_profile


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


def call_chat_api_json(
    *,
    api_key: str,
    base_url: str,
    model: str,
    messages: list[dict],
    max_tokens: int,
    temperature: float,
    max_retry: int = 3,
) -> dict:
    current_messages = list(messages)
    last_error = ""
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
                {"role": "user", "content": f"请只返回一个合法 JSON 对象。错误：{last_error}"},
            ]
            continue
        try:
            payload = json.loads(json_text)
            if not isinstance(payload, dict):
                raise ValueError("JSON 顶层必须是对象")
            if not isinstance(payload.get("dimensions"), list) or not payload["dimensions"]:
                raise ValueError("缺少非空 dimensions 字段")
            return payload
        except (json.JSONDecodeError, ValueError, RuntimeError) as exc:
            last_error = str(exc)
            if attempt >= max_retry:
                break
            current_messages = [
                *current_messages,
                {"role": "assistant", "content": content},
                {"role": "user", "content": f"你的 JSON 不合法或缺少 dimensions 字段（{exc}）。请重新只返回一个合法 JSON 对象。"},
            ]
            continue
    raise RuntimeError(f"API JSON 调用最终失败（重试 {max_retry} 次）: {last_error}")


def _rubric_markdown(rubric: dict) -> str:
    lines = [
        f"# {rubric.get('rubric_id', 'final_rubric')}",
        "",
        f"- rubric_id: `{rubric.get('rubric_id', '')}`",
        f"- provenance: {json.dumps(rubric.get('provenance', {}), ensure_ascii=False)}",
        f"- hard_constraints: {', '.join(rubric.get('hard_constraints', [])) or 'None'}",
        "",
    ]
    for dimension in rubric.get("dimensions", []):
        lines.extend([f"## {dimension.get('dimension_id', '')} {dimension.get('name', '')}", "", f"- weight: {dimension.get('weight')}", ""])
        for criterion in dimension.get("criteria", []):
            lines.extend(
                [
                    f"### {criterion.get('criterion_id', '')} {criterion.get('name', criterion.get('title', ''))}",
                    "",
                    criterion.get("description", criterion.get("criterion_intent", "")),
                    "",
                    f"- full_score: {criterion.get('full_score')}",
                    f"- scoring_guidance: {criterion.get('scoring_guidance') or 'None'}",
                    f"- key_checks: {', '.join(criterion.get('key_checks', [])) or 'None'}",
                    f"- failure_tests: {', '.join(criterion.get('failure_tests', [])) or 'None'}",
                    "",
                ]
            )
    return "\n".join(lines).strip() + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="纯 Python final rubric 融合")
    parser.add_argument("--branch-rubrics-dir", default="runs/rubric_coevolve/CUMCM2026D/branches")
    parser.add_argument("--problem-analysis", default="runs/problem_analysis_prompts/CUMCM2026D/problem_analysis.md")
    parser.add_argument("--output-root", default="runs/rubric_coevolve/CUMCM2026D/final")
    parser.add_argument("--api-key", default=None)
    parser.add_argument("--base-url", default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--llm-config", default=None, help="缺省为 ./private/llm_config.json")
    parser.add_argument("--llm-profile", default="deepseek_reasoner")
    parser.add_argument("--max-tokens", type=int, default=12000)
    parser.add_argument("--temperature", type=float, default=0.2)
    args = parser.parse_args()

    llm = load_llm_profile(args.llm_config, args.llm_profile)
    args.api_key = args.api_key or llm["api_key"]
    args.base_url = args.base_url or llm["base_url"]
    args.model = args.model or llm["model"]

    branches_root = Path(args.branch_rubrics_dir).resolve()
    analysis_path = Path(args.problem_analysis).resolve()
    output_root = Path(args.output_root).resolve()

    if not branches_root.exists():
        print(f"[error] branches 目录不存在: {branches_root}", file=sys.stderr)
        return 1
    if not analysis_path.exists():
        print(f"[error] problem analysis 不存在: {analysis_path}", file=sys.stderr)
        return 1

    branch_rubrics: list[dict] = []
    for branch_dir in sorted(branches_root.iterdir()):
        final_rubric = branch_dir / "final" / "refined_rubric.json"
        if not final_rubric.exists():
            print(f"[skip] 无 final refined rubric: {branch_dir.name}")
            continue
        try:
            rubric = json.loads(final_rubric.read_text(encoding="utf-8"))
            if not isinstance(rubric, dict) or not isinstance(rubric.get("dimensions"), list):
                raise ValueError("rubric 缺少 dimensions")
            branch_rubrics.append(rubric)
            print(f"[ok] 已收集 {branch_dir.name} ({len(rubric.get('dimensions', []))} dimensions)")
        except Exception as exc:  # noqa: BLE001
            print(f"[warn] 跳过 {branch_dir.name}: {exc}", file=sys.stderr)

    if not branch_rubrics:
        print("[error] 没有可融合的 branch rubric", file=sys.stderr)
        return 1

    problem_analysis_text = analysis_path.read_text(encoding="utf-8")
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
    print(f"[api] fusing {len(branch_rubrics)} branch rubrics ...")
    fused = call_chat_api_json(
        api_key=args.api_key,
        base_url=args.base_url,
        model=args.model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=args.max_tokens,
        temperature=args.temperature,
    )
    fused.setdefault("rubric_id", "CUMCM2026D_final_rubric_v1")
    fused.setdefault("hard_constraints", [])
    fused.setdefault("provenance", {"source": "final_rubric_fusion_api", "version": 1})

    dims = fused.get("dimensions", [])
    total = sum(float(d.get("weight", 0.0)) for d in dims)
    if total > 0:
        for d in dims:
            d["weight"] = round(float(d.get("weight", 0.0)) / total, 6)
    else:
        for d in dims:
            d["weight"] = 1.0 / max(len(dims), 1)

    output_root.mkdir(parents=True, exist_ok=True)
    (output_root / "final_rubric.json").write_text(
        json.dumps(fused, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output_root / "final_rubric.md").write_text(_rubric_markdown(fused), encoding="utf-8")
    (output_root / "source_branch_rubrics.json").write_text(
        json.dumps(branch_rubrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (output_root / "fusion_manifest.json").write_text(
        json.dumps(
            {
                "problem_analysis_path": str(analysis_path),
                "branch_rubrics_dir": str(branches_root),
                "source_count": len(branch_rubrics),
                "final_rubric_id": fused.get("rubric_id"),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"[done] final_rubric.json: {output_root / 'final_rubric.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
