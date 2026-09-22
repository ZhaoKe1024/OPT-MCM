#!/usr/bin/env python3
"""纯 Python 版 aggregated refined rubric 聚合器（不依赖 Claude Code，仅用 stdlib urllib）。

复刻 scripts/build_aggregated_refined_rubric_with_llm.py 的聚合逻辑，但把 LLM 调用
替换为从 ./private/llm_config.json 读取 deepseek_reasoner 配置的纯 urllib 调用。

输入：
  - 多个分支的 refined_rubric.json（criteria 形式，来自 solution-rubric co-evolve）
输出（默认 output-prefix = aggregated_refined_rubric）：
  - <output_dir>/aggregated_refined_rubric.json           聚合后的 criteria 列表
  - <output_dir>/aggregated_refined_rubric_mapping.json   mapping（含 source_rubrics 字段）
  - <output_dir>/aggregated_refined_rubric_plan.json      LLM 规划结构

用法示例：
  python scripts/run_aggregated_refined_rubric_api.py \
    --rubric D01=runs/rubric_coevolve/CUMCM2026D/branches/direction_01_milp_conflict_graph/final/refined_rubric.json \
    --rubric D02=.../direction_02_grid_resource_packing/final/refined_rubric.json \
    ... \
    --output-dir runs/rubric_coevolve/CUMCM2026D/aggregated
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import build_aggregated_refined_rubric_with_llm as agg  # noqa: E402

DEFAULT_LLM_CONFIG = ROOT / "private" / "llm_config.json"
DEFAULT_LLM_PROFILE = "deepseek_reasoner"


# ---------------------------------------------------------------------------
# 配置读取（匿名化：从 ./private/llm_config.json 读取，不硬编码 api_key）
# ---------------------------------------------------------------------------
def load_llm_profile(config_path: Path, profile: str) -> dict[str, str]:
    if not config_path.exists():
        raise FileNotFoundError(f"LLM config not found: {config_path}")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if profile not in config:
        raise KeyError(f"LLM profile '{profile}' not found in {config_path}")
    payload = config[profile]
    required = ["api_key", "base_url", "model_name"]
    for key in required:
        if not payload.get(key):
            raise ValueError(f"LLM profile '{profile}' missing '{key}'")
    return {
        "api_key": str(payload["api_key"]),
        "base_url": str(payload["base_url"]),
        "model": str(payload["model_name"]),
    }


# ---------------------------------------------------------------------------
# 纯 urllib API 调用（OpenAI 兼容）
# ---------------------------------------------------------------------------
def call_chat_api_json(
    *,
    api_key: str,
    base_url: str,
    model: str,
    system_prompt: str,
    user_payload: dict[str, Any],
    temperature: float = 1.0,
    max_tokens: int = 12000,
    timeout: int = 900,
    max_retry: int = 3,
) -> dict[str, Any]:
    url = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False, indent=2)},
        ],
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

    current_payload = payload
    last_error: str = ""
    for attempt in range(max_retry + 1):
        try:
            request = urllib.request.Request(url, data=json.dumps(current_payload).encode("utf-8"), headers=headers, method="POST")
            with urllib.request.urlopen(request, timeout=timeout) as response:
                response_text = response.read().decode("utf-8")
            response_data = json.loads(response_text)
            if "error" in response_data:
                raise RuntimeError(f"API error payload: {response_data['error']}")

            message = response_data["choices"][0]["message"]
            content = (message.get("content") or "").strip()
            if not content:
                reasoning = (message.get("reasoning_content") or "").strip()
                if reasoning:
                    content = reasoning
            if not content:
                finish = response_data["choices"][0].get("finish_reason", "")
                raise RuntimeError(f"API returned empty content (finish_reason={finish})")

            # 提取 JSON（优先代码块，其次首个 {...} 跨度为全文）
            json_text: str | None = None
            fence = None
            try:
                import re

                fence = re.search(r"```(?:json)?\s*\n(.*?)```", content, flags=re.DOTALL)
            except Exception:  # noqa: BLE001
                pass
            if fence:
                json_text = fence.group(1).strip()
            else:
                first = content.find("{")
                last = content.rfind("}")
                if first != -1 and last > first:
                    json_text = content[first : last + 1].strip()
            if json_text is None:
                raise RuntimeError(f"未找到 JSON 块: {content[:300]}")

            parsed = json.loads(json_text)
            if not isinstance(parsed, dict):
                raise ValueError("JSON 顶层必须是对象")
            return parsed
        except (json.JSONDecodeError, ValueError, RuntimeError, urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            last_error = str(exc)
            if attempt >= max_retry:
                break
            # 重试时把错误反馈给模型
            retry_messages = list(current_payload["messages"])
            retry_messages.append({"role": "assistant", "content": content if "content" in dir() else ""})
            retry_messages.append(
                {
                    "role": "user",
                    "content": f"你的 JSON 不合法或缺失（{exc}）。请重新只返回一个合法 JSON 对象。",
                }
            )
            current_payload = dict(payload)
            current_payload["messages"] = retry_messages
            time.sleep(min(2**attempt, 8))

    raise RuntimeError(f"API JSON 调用最终失败（重试 {max_retry} 次）: {last_error}")


# ---------------------------------------------------------------------------
# 聚合流程（复刻 build_aggregated_refined_rubric_with_llm.build_outputs）
# ---------------------------------------------------------------------------
def build_outputs_api(
    *,
    rubric_specs: dict[str, Path],
    llm: dict[str, str],
    criterion_id_prefix: str,
    enable_audit: bool,
    temperature: float,
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    source_rubrics = agg._load_source_rubrics(rubric_specs)
    draft_plan = call_chat_api_json(
        api_key=llm["api_key"],
        base_url=llm["base_url"],
        model=llm["model"],
        system_prompt=agg.SYSTEM_PROMPT,
        user_payload=agg._prompt_payload(source_rubrics),
        temperature=temperature,
    )
    plan = (
        call_chat_api_json(
            api_key=llm["api_key"],
            base_url=llm["base_url"],
            model=llm["model"],
            system_prompt=agg.AUDIT_SYSTEM_PROMPT,
            user_payload=agg._audit_prompt_payload(source_rubrics, draft_plan),
            temperature=temperature,
        )
        if enable_audit
        else draft_plan
    )

    selected_refs = agg._normalize_selected_order(plan, source_rubrics)
    families = agg._normalize_families(plan, source_rubrics)
    coverage = agg._normalize_source_coverage(plan, source_rubrics)
    coverage = agg._fill_missing_coverage_fields(coverage, families)
    selected_refs, families, coverage = agg._repair_plan_consistency(selected_refs, families, coverage)
    coverage = agg._fill_missing_coverage_fields(coverage, families)
    agg._validate_plan(source_rubrics, selected_refs, families, coverage)

    criterion_id_map = agg._build_criterion_id_map(selected_refs, criterion_id_prefix)
    aggregated_rubric = agg._clone_selected_criteria(source_rubrics, selected_refs, criterion_id_map)
    mapping_payload = agg._build_mapping_payload(source_rubrics, selected_refs, criterion_id_map, families, coverage)
    return aggregated_rubric, mapping_payload, plan


def main() -> int:
    parser = argparse.ArgumentParser(description="纯 Python 版 aggregated refined rubric 聚合器")
    parser.add_argument("results_dir", nargs="?", help="可选：自动发现 refined_rubric.json 的 results 目录")
    parser.add_argument("--rubric", action="append", help="重复参数：KEY=PATH 或 PATH（自动标为 R1, R2, ...）")
    parser.add_argument("--results-dir", dest="results_dir_option", help="--results-dir 别名")
    parser.add_argument("--min-round", type=int, default=2, help="自动发现时要求的最小 round 数，默认 2")
    parser.add_argument("--output-dir", help="输出目录；使用自动发现时缺省为 results 目录")
    parser.add_argument("--output-prefix", default="aggregated_refined_rubric")
    parser.add_argument("--criterion-id-prefix", default="A")
    parser.add_argument("--enable-audit", action="store_true", help="额外跑一次 LLM 审计修正 pass")
    parser.add_argument("--llm-config", default=str(DEFAULT_LLM_CONFIG))
    parser.add_argument("--llm-profile", default=DEFAULT_LLM_PROFILE)
    parser.add_argument("--temperature", type=float, default=1.0)
    parser.add_argument("--max-tokens", type=int, default=12000)
    args = parser.parse_args()

    auto_results_dir_raw = args.results_dir_option or args.results_dir
    if args.rubric and auto_results_dir_raw:
        print("[error] 不能同时使用 --rubric 和 results 目录", file=sys.stderr)
        return 1
    if not args.rubric and not auto_results_dir_raw:
        print("[error] 必须提供 --rubric 或 results 目录", file=sys.stderr)
        return 1
    if args.min_round < 1:
        print("[error] --min-round 至少为 1", file=sys.stderr)
        return 1

    rubric_specs: dict[str, Path] = {}
    if args.rubric:
        for index, raw in enumerate(args.rubric, start=1):
            key, path = agg._parse_rubric_arg(raw, auto_index=index)
            if key in rubric_specs:
                print(f"[error] 重复 rubric key: {key}", file=sys.stderr)
                return 1
            rubric_specs[key] = path
    else:
        rubric_specs = agg._discover_rubrics_from_results_dir(Path(auto_results_dir_raw), args.min_round)
        if not rubric_specs:
            print(f"[error] 未在 {Path(auto_results_dir_raw).resolve()} 下发现 round >= {args.min_round} 的 refined_rubric.json", file=sys.stderr)
            return 1

    if len(rubric_specs) < 2:
        print("[error] 至少需要 2 个 rubric 才能聚合", file=sys.stderr)
        return 1

    if args.output_dir:
        output_dir = Path(args.output_dir).resolve()
    elif auto_results_dir_raw:
        output_dir = Path(auto_results_dir_raw).resolve()
    else:
        print("[error] 使用显式 --rubric 时必须提供 --output-dir", file=sys.stderr)
        return 1

    llm = load_llm_profile(Path(args.llm_config).resolve(), args.llm_profile)
    print(f"[api] model={llm['model']} base_url={llm['base_url']}")
    print(f"[agg] 聚合 {len(rubric_specs)} 个 source rubrics: {', '.join(rubric_specs.keys())}")

    aggregated_rubric, mapping_payload, plan = build_outputs_api(
        rubric_specs=rubric_specs,
        llm=llm,
        criterion_id_prefix=args.criterion_id_prefix,
        enable_audit=args.enable_audit,
        temperature=args.temperature,
    )

    output_rubric, output_mapping, output_plan = agg._build_output_paths(output_dir, args.output_prefix)
    agg._write_json(output_rubric, aggregated_rubric)
    agg._write_json(output_mapping, mapping_payload)
    agg._write_json(output_plan, plan)

    print(f"[done] aggregated rubric: {output_rubric}")
    print(f"[done] mapping: {output_mapping}")
    print(f"[done] plan: {output_plan}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
