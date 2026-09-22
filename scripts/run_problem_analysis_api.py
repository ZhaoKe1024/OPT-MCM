#!/usr/bin/env python3
"""纯 Python 版问题分析工作流（不依赖 Claude Code / conda / bash）。

复刻自 rubric_workflow.workflow.problem_analysis_prompt 的 prompt 构建逻辑：
  - 题目目录解析（resolve_problem_dir）
  - 分析 prompt 渲染（ClaudeProblemAnalysisPromptBuilder）
将渲染后的 prompt 与题目目录的数据摘要一起发送给任意 OpenAI 兼容 API
（默认使用用户给定的 DeepSeek 配置），最终在题目目录下生成
`problem_analysis.md` 问题分析报告。

用法:
  python scripts/run_problem_analysis_api.py --problem-dir ./dataset/CUMCM2026D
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

DEFAULT_API_KEY = "sk-64581df36d904147a70ca7650d1c7db6"
DEFAULT_BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL_NAME = "deepseek-v4-pro"

# 复刻 rubric_workflow/services/problem_analysis.py 中的内置分析模板
DEFAULT_PROBLEM_ANALYSIS_TEMPLATE = """# 数学建模问题分析任务

你是数学建模问题分析专家。你的唯一任务是对数学建模题目进行深度问题分析，输出一份可复用的分析文档，让后续 agent 不必反复回看原题也能准确理解任务边界。

输入信息：
- 题目目录：{{PROBLEM_DIR}}
- 分析输出目录：{{ANALYSIS_OUTPUT_DIR}}
- 分析输出文件：{{ANALYSIS_OUTPUT_PATH}}

工作要求：
1. 递归扫描题目目录，识别题面、附件、模板、数据、图片和补充说明。
2. 分析题目背景、子问题、输入输出、显式约束、隐式约束、关键术语、风险点和歧义点。
3. 不要开始求解，不要写代码，不要给最终方案，不要把某一种算法说成唯一正确路线。
4. 可以总结若干潜在解答方向，但只能点到为止，重点仍然是题目分析本身。
5. 结论必须尽量来自题面与附件；不确定之处要明确标注。

输出要求：
1. 只写一个 Markdown 文件：{{ANALYSIS_OUTPUT_PATH}}
2. 文档要可读、可复用、可直接给后续 solver 使用。
3. 完成后只需简短回复写入了哪个文件，以及是否存在影响后续工作的缺失信息或歧义。
"""


# ---------------------------------------------------------------------------
# 题目目录解析（复刻 rubric_workflow/services/problem_analysis.py）
# ---------------------------------------------------------------------------
def resolve_problem_dir(problem_dir: str | Path, workspace_root: str | Path | None = None) -> Path:
    raw_path = Path(problem_dir)
    if raw_path.is_absolute():
        return raw_path.resolve()

    workspace = Path(workspace_root).resolve() if workspace_root is not None else Path.cwd().resolve()
    candidate = (workspace / raw_path).resolve()
    if candidate.exists():
        return candidate

    nested_candidate = (workspace / "国赛题目" / raw_path).resolve()
    if nested_candidate.exists():
        return nested_candidate

    return nested_candidate


# ---------------------------------------------------------------------------
# Prompt 渲染（复刻 ClaudeProblemAnalysisPromptBuilder.render）
# ---------------------------------------------------------------------------
def render_analysis_prompt(
    *,
    problem_dir: Path,
    output_root: Path,
    prompt_template_path: str | Path | None = None,
) -> str:
    template = DEFAULT_PROBLEM_ANALYSIS_TEMPLATE
    if prompt_template_path is not None:
        template_file = Path(prompt_template_path)
        if template_file.exists():
            template = template_file.read_text(encoding="utf-8")

    replacements = {
        "PROBLEM_DIR": str(problem_dir),
        "ANALYSIS_OUTPUT_DIR": str(output_root),
        "ANALYSIS_OUTPUT_PATH": str(output_root / "problem_analysis.md"),
    }
    rendered = template
    for key, value in replacements.items():
        rendered = rendered.replace(f"{{{{{key}}}}}", value)
    return rendered


# ---------------------------------------------------------------------------
# 数据扫描：目录清单 + 题面 + Excel 结构摘要
# ---------------------------------------------------------------------------
def scan_problem_dir(problem_dir: Path) -> str:
    lines: list[str] = []
    lines.append(f"题目目录: {problem_dir.resolve()}")

    files = sorted(p for p in problem_dir.rglob("*") if p.is_file())
    lines.append(f"文件清单（共 {len(files)} 个文件）:")
    for path in files:
        try:
            size = path.stat().st_size
        except OSError:
            size = -1
        lines.append(f"- {path.relative_to(problem_dir)} ({size} bytes)")

    # 题面（优先读取 CUMCM 主文件）
    for md in sorted(problem_dir.glob("*.md")):
        text = md.read_text(encoding="utf-8", errors="replace")
        lines.append(f"\n===== 题面文件 {md.name}（前 200 行）=====")
        lines.extend(text.splitlines()[:200])
        break

    # Excel 附件结构
    try:
        import openpyxl  # type: ignore
    except Exception as exc:  # noqa: BLE001
        lines.append(f"[警告] 无法导入 openpyxl: {exc}")
        openpyxl = None

    if openpyxl is not None:
        for xlsx in sorted(problem_dir.rglob("*.xlsx")):
            try:
                lines.append(f"\n===== 附件 {xlsx.relative_to(problem_dir)} 结构 =====")
                wb = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
                for ws in wb.worksheets:
                    lines.append(f"[sheet] {ws.title}: max_row={ws.max_row}, max_column={ws.max_column}")
                    for i, row in enumerate(ws.iter_rows(values_only=True)):
                        lines.append("  | " + " | ".join("" if c is None else str(c) for c in row))
                        if i >= 9:
                            break
                wb.close()
            except Exception as exc:  # noqa: BLE001
                lines.append(f"[无法读取 {xlsx.name}: {exc}]")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 纯 urllib 调用 OpenAI 兼容 API
# ---------------------------------------------------------------------------
def call_chat_api(
    *,
    api_key: str,
    base_url: str,
    model: str,
    messages: list[dict],
    max_tokens: int = 20000,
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


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(description="纯 Python 版问题分析工作流")
    parser.add_argument("--problem-dir", required=True, help="题目目录（相对或绝对路径）")
    parser.add_argument("--output-root", default=None, help="输出目录；缺省与题目目录相同")
    parser.add_argument("--workspace-root", default=None)
    parser.add_argument("--prompt-template", default="configs/prompts/problem_analysis_claude.txt")
    parser.add_argument("--api-key", default=DEFAULT_API_KEY)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--model", default=DEFAULT_MODEL_NAME)
    parser.add_argument("--max-tokens", type=int, default=20000)
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--skip-if-exists", action="store_true", help="problem_analysis.md 已存在时跳过生成")
    args = parser.parse_args()

    problem_path = resolve_problem_dir(args.problem_dir, workspace_root=args.workspace_root)
    if not problem_path.exists():
        print(f"[error] 题目目录不存在: {problem_path}", file=sys.stderr)
        return 1

    output_root = Path(args.output_root).resolve() if args.output_root else problem_path.resolve()
    output_root.mkdir(parents=True, exist_ok=True)
    analysis_output_path = output_root / "problem_analysis.md"

    if args.skip_if_exists and analysis_output_path.exists():
        print(f"[skip] 已存在分析报告: {analysis_output_path}")
        return 0

    # 1) 渲染 prompt（保留中间产物，便于审计）
    prompt_text = render_analysis_prompt(
        problem_dir=problem_path,
        output_root=output_root,
        prompt_template_path=args.prompt_template,
    )
    prompt_path = output_root / "problem_analysis_claude_input.md"
    prompt_path.write_text(prompt_text, encoding="utf-8")
    print(f"[prompt] 已写入渲染 prompt: {prompt_path}")

    # 2) 扫描数据附件
    data_summary = scan_problem_dir(problem_path)
    print(f"[scan] 数据摘要长度: {len(data_summary)} 字符")

    # 3) 调用 API
    system_prompt = (
        "你是数学建模问题分析专家。你的输出必须是完整、可直接保存为 Markdown 的问题分析报告。"
        "只输出 Markdown 正文，不要用代码块包裹整个报告。"
        "不要开始求解，不要写代码，不要给最终方案，不要把某一种算法说成唯一正确路线。"
    )
    user_prompt = (
        f"{prompt_text}\n\n"
        f"[自动扫描的题目目录与数据摘要]\n{data_summary}\n\n"
        "请现在输出完整的 problem_analysis.md 内容（Markdown 全文）。"
        "内容应包含：题目背景、子问题拆解、输入输出、显式约束、隐式约束、关键术语、风险点与歧义点、潜在解答方向（点到为止）。"
    )
    print(f"[api] 调用 {args.model} @ {args.base_url} ...")
    content = call_chat_api(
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

    # 4) 写入报告
    analysis_output_path.write_text(content + "\n", encoding="utf-8")
    print(f"[ok] 问题分析报告已生成: {analysis_output_path}")
    print(f"[ok] 报告字符数: {len(content)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
