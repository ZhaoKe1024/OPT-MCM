#!/usr/bin/env python3
"""纯 Python 版 Problem Analysis Prompt Generator（不依赖 Claude Code / conda / bash）。

复刻 `rubric_workflow.workflow.problem_analysis_prompt` 的完整工作流：
  1. 渲染并写入 problem_analysis_claude_input.md
  2. 若 problem_analysis.md 不存在（或 --force-analysis），调用 OpenAI 兼容 API 生成分析报告
  3. 渲染并写入 solution_directions/solution_direction_generator_claude_input.md
  4. 调用 API 生成 solution_direction_manifest.json 与 solution_direction_overview.md
  5. 渲染每个方向的 solver prompt 到 solution_directions/prompts/*.md

默认输出目录与 src/README.md 攻略一致：
  runs/problem_analysis_prompts/<problem_dir_name>/

API 调用仅使用 Python 标准库 urllib，不依赖 ClaudeCode / Codex / Hermes / Openclaw 等任何外部产品。

用法:
  python scripts/run_problem_analysis_prompt_api.py --problem-dir ./dataset/CUMCM2026D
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

DEFAULT_RESULTS_ROOT = Path("runs") / "results"
DEFAULT_PROBLEMSET_ROOT = Path("国赛题目")

# ---------------------------------------------------------------------------
# 模板（复刻自 rubric_workflow/services/problem_analysis.py）
# ---------------------------------------------------------------------------
DEFAULT_CLAUDE_PROBLEM_ANALYSIS_TEMPLATE = """# 数学建模问题分析任务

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

DEFAULT_DIRECTION_SYNTHESIS_TEMPLATE = """# 数学建模多方向解法设计任务

你现在已经完成了题目分析。不要重新做题目分析，也不要直接开始完整求解。你的任务是基于现有题目分析，为后续并行 solver 设计一组“真正有区分度的解答方向”。

输入信息：
- 题目目录：{{PROBLEM_DIR}}
- 已有题目分析：{{ANALYSIS_OUTPUT_PATH}}
- 方向输出目录：{{DIRECTION_ROOT}}
- 方向清单 JSON：{{DIRECTION_MANIFEST_PATH}}
- 方向总览 Markdown：{{DIRECTION_OVERVIEW_PATH}}

目标：
产出 4 到 6 个彼此有实质差异的解答方向，供后续 Claude 在不同对话分支中分别推进。

方向设计原则：
1. 方向必须从题目结构出发，而不是套固定模板。
2. 方向之间必须在建模视角、分解方式、求解策略、验证重点或鲁棒性处理上存在真实差异。
3. 不要只改名称或措辞；如果底层方法几乎一样，就算同一方向。
4. 方向要覆盖“可能正确但偏好不同”的路线，而不只保留你最喜欢的一条。
5. 每个方向都要明确：
   - 它优先解决什么
   - 它依赖什么核心建模假设或中间表示
   - 它最适合题目的哪些子问题
   - 它最大的工程风险和失真风险是什么
   - 后续 solver 应该重点补哪些证据
6. 不要直接给最终数值答案，不要写完整代码，不要替后续 solver 把题做完。

请你完成两件事：
1. 写一个 JSON 文件到 {{DIRECTION_MANIFEST_PATH}}
2. 写一个 Markdown 总览到 {{DIRECTION_OVERVIEW_PATH}}

JSON 格式要求：
{
  "problem_name": "<题目名>",
  "design_principles": ["..."],
  "directions": [
    {
      "direction_id": "direction_01_xxx",
      "label": "方向标题",
      "method_family": "方法家族短名",
      "rationale": "为什么这是一个独立且合理的解法方向",
      "best_for": ["最适合处理的子问题或任务"],
      "core_commitments": ["该方向坚持的核心建模选择"],
      "solver_focus": ["后续 solver 执行时必须优先做的事"],
      "required_evidence": ["该方向必须产出的证据或验证"],
      "key_risks": ["该方向最需要防范的风险"]
    }
  ]
}

附加要求：
1. direction_id 使用英文、数字、下划线，且彼此唯一。
2. directions 至少 4 个，至多 6 个。
3. 每个数组至少写 2 条具体内容，避免空泛表述。
4. 如果某条方向只是另一条方向的轻微变体，就不要保留。
5. Markdown 总览要概括这些方向的差异，并说明为什么它们能形成有价值的多样性。
6. JSON 字符串内容里如果需要强调术语，不要使用 ASCII 双引号 `"`；改用中文引号“...”或括号，否则会破坏 JSON 解析。

完成后只需简短回复：你写入了哪些文件，以及方向数量。
"""

DEFAULT_SOLVER_DIRECTION_PROMPT_TEMPLATE = """你是一个求解运筹优化数学建模题目的专家。你只能依赖当前仓库中的题目目录、数据文件、你自己生成的中间结果以及我给你的要求来工作。

关键信息：
1. 我的结果输出格式模板放在 submission_schema.md ，必须严格符合这个模板。
2. 执行代码应该使用 conda 中的 mathmodel 虚拟环境。
3. 本次任务不需要生成论文，不需要生成 summary.md，重点是得到结构化结果和可运行代码。
4. 除非题目目录不存在、关键输入文件损坏到无法读取，或者 submission_schema.md 本身缺失，否则不要向我追问，直接自主完成。

本次输入：
● 题目目录：{{PROBLEM_DIR}}
● 输出目录：{{DIRECTION_OUTPUT_DIR}}

总目标：
在 {{DIRECTION_OUTPUT_DIR}} 下完成一次完整的数学建模解题，生成满足 submission_schema.md 约束的最终提交结果，以及支持该结果的代码、日志和中间产物。

这次不是自由发挥，而是按我指定的“候选实现方向”来推进。你必须优先沿着下面的路线建模、编码、验证；如果中途发现该路线的某一个局部不可行，可以做局部替换，但不要整体偏离该方向。

【本次候选实现方向】
- 方向编号：{{DIRECTION_ID}}
- 方向名称：{{DIRECTION_LABEL}}
- 方法家族：{{METHOD_FAMILY}}
- 核心思路：{{DIRECTION_RATIONALE}}

【本方向最适合处理的内容】
{{BEST_FOR_BLOCK}}

【本方向坚持的核心建模选择】
{{CORE_COMMITMENTS_BLOCK}}

【本方向的执行重点】
{{SOLVER_FOCUS_BLOCK}}

【本方向必须产出的证据】
{{REQUIRED_EVIDENCE_BLOCK}}

【本方向需要重点防范的风险】
{{KEY_RISKS_BLOCK}}

【共享题目分析上下文】
下面这份题目分析是上游已经生成好的共享上下文。你必须先充分利用它，再去扫描题目目录、读取附件和求解。若题面与分析存在冲突，以题面原文和附件为准，同时在日志和结果说明中记录冲突。

--- BEGIN PROBLEM ANALYSIS ---
{{PROBLEM_ANALYSIS}}
--- END PROBLEM ANALYSIS ---

【提交结果模板】
submission schema 路径：submission_schema.md
你不能只知道“有这个文件”，而是必须主动读取该文件，并把其中要求转化为可执行的输出约束，在最终产出前逐项自检。

你必须遵循下面的执行流程，按顺序推进：
第一阶段：建立输出目录与任务边界
1. 创建并确认输出目录 {{DIRECTION_OUTPUT_DIR}} 存在。
2. 在 {{DIRECTION_OUTPUT_DIR}} 下至少维护这些内容：
  ○ code/：保存你编写和修改后的 Python 代码
  ○ results/：保存中间结果、表格、图片、json、csv、txt 等
  ○ logs/：保存运行日志、报错日志、调试日志
  ○ 最终提交文件：必须符合 submission_schema.md
  ○ 结果报告主文件：必须固定写到 `{{DIRECTION_OUTPUT_DIR}}/results/solution_report.md`
  ○ 结果报告主文件是后续 rubric 评估与迭代的唯一报告入口，不要改用其他文件名代替，不要只把完整报告写在 `submission_final.md` 或其他位置
3. 先读取 submission_schema.md，明确最终需要输出的字段、文件结构、命名要求、内容类型、是否需要数值结果、文本说明、文件列表等。
4. 在任何正式求解动作前，先把 submission_schema.md 的要求转化为你的内部验收标准；后续所有工作都必须围绕“最终能否生成符合 schema 的结果”来展开。

第二阶段：扫描题目目录并识别材料
1. 递归扫描 {{PROBLEM_DIR}}，识别：
   ○ 题面文件
   ○ 数据文件
   ○ 图片或图表附件
   ○ 说明文档
   ○ 其他可能有用的材料
2. 优先识别最可能作为题面主文件的内容，例如 .md、.txt、.pdf、.docx 等。
3. 列出你识别到的关键文件，并判断每个文件在求解中的作用：
   ○ 主题面
   ○ 数据源
   ○ 补充说明
   ○ 可忽略附件
4. 如果目录里有多个题面或多个版本，优先选择信息最完整、最正式的一份作为主题面，但也要必要时交叉参考其他文件。

第三阶段：读取题面并重构任务定义
1. 阅读题面，提炼出：
   ○ 题目背景
   ○ 需要解决的核心问题
   ○ 子问题划分
   ○ 输入数据是什么
   ○ 输出要求是什么
   ○ 评价指标或隐含目标是什么
   ○ 是否有约束条件、边界条件、业务规则、现实假设
2. 把题目重述为一组可执行的建模任务，而不是停留在自然语言复述。
3. 明确哪些问题必须通过代码计算得到，哪些可以通过规则推导、统计分析、优化求解、仿真或拟合得到。
4. 如果题目存在多问，尽量拆成可独立求解的阶段，但要注意前后依赖关系。

第四阶段：分析数据与附件
1. 对所有关键数据文件做结构分析：
   ○ 文件类型
   ○ 行列规模
   ○ 字段含义
   ○ 缺失值、异常值、编码问题
   ○ 是否需要清洗、转换、聚合、特征构造
2. 若存在 Excel 文件，先将可用数据整理为更稳定的中间格式，例如 csv。
3. 对图像、示意图、流程图、表格截图等附件，提取对建模有帮助的信息。
4. 把清洗后的中间数据、字段说明、关键统计摘要保存到 {{DIRECTION_OUTPUT_DIR}}/results/。
5. 不要盲目读取全部大文件内容；要优先做结构化理解，再读取必要部分。

第五阶段：制定求解策略
1. 基于题目和数据，给出针对各子问题的求解方案，方案要具体到：
   ○ 使用什么模型或方法
   ○ 为什么适合这个子问题
   ○ 需要哪些输入
   ○ 预期产出什么结果
2. 方法可以包括但不限于：
   ○ 描述统计与可视化
   ○ 回归、分类、聚类
   ○ 时间序列分析
   ○ 优化模型
   ○ 图模型
   ○ 仿真
   ○ 启发式算法
   ○ 多目标决策
   ○ 评价指标构建
3. 如果一个方法不确定是否有效，允许你先做小规模试验验证，再决定是否作为主方案。
4. 优先选择可执行、可验证、可复现实验结果的方法，而不是只追求复杂模型。

第六阶段：编写代码并执行
1. 你编写的所有正式代码都保存在 {{DIRECTION_OUTPUT_DIR}}/code/。
2. 执行代码应该使用 conda 中的 mathmodel 虚拟环境。
3. 运行脚本时，要确保路径稳健，尽量使用相对清晰、可复现的路径处理。
4. 每个关键子问题都应有对应的代码或明确的计算过程。
5. 运行代码后，把关键输出保存到 {{DIRECTION_OUTPUT_DIR}}/results/，不要只打印在终端里。
6. 在 {{DIRECTION_OUTPUT_DIR}}/logs/ 中保留关键执行日志、错误日志、调试记录。

第七阶段：错误恢复与迭代
1. 如果代码报错，不要只改表面错误信息，要先判断错误类型：
   ○ 路径错误
   ○ 编码错误
   ○ 数据格式错误
   ○ 缺失依赖
   ○ 算法失败
   ○ 数值不稳定
   ○ 结果不合理
2. 根据错误类型执行不同恢复策略：
   ○ 数据或路径错误：回到数据读取和预处理阶段修复
   ○ 建模失败或结果异常：回到建模方案阶段调整方法或假设
   ○ 单个脚本失败：优先局部修复，而不是推翻全部流程
3. 你必须进行必要的多轮“写代码 -> 运行 -> 检查 -> 修复 -> 再运行”循环，直到得到尽可能完整且可信的结果。
4. 如果某个子问题确实无法完整解决，也要给出当前最优可交付版本，并把限制记录在最终提交内容允许的位置或配套结果文件中。

第八阶段：结果校验
1. 你得到结果后，不能立刻结束，必须主动校验：
   ○ 数值量级是否合理
   ○ 约束是否满足
   ○ 各子问题结果是否彼此矛盾
   ○ 输出字段是否齐全
   ○ 文件路径是否真实存在
   ○ 结果是否与题意一致
2. 若题目有明显业务常识或物理常识，检查结果是否违反常识。
3. 如果发现结果不合理，优先修正模型、参数、数据处理或实现逻辑，再重新执行。

第九阶段：构造最终提交结果
1. 重新读取 submission_schema.md，严格按模板生成最终输出。
2. 最终提交结果必须完全符合 submission_schema.md 的字段结构、命名和类型要求。
3. 如果 schema 要求引用结果文件、代码文件、图表文件或说明字段，确保这些文件真实存在于 {{DIRECTION_OUTPUT_DIR}} 下。
4. 若 schema 中存在可填写的说明项，应简洁、具体地说明：
   ○ 方法
   ○ 关键结果
   ○ 局限性
但不要写成论文。
5. 不要输出不符合 schema 的自定义结构来替代正式结果。
6. 无论最终提交文件名是什么，你都必须另外生成并维护 `{{DIRECTION_OUTPUT_DIR}}/results/solution_report.md`，其中放置完整、可读、可直接用于 rubric 评估的详细解题报告；该文件不能缺失，不能只写提纲，不能只放摘要。

第十阶段：最终自检并结束
在结束前，你必须逐项确认：
1. 是否已经读取并遵守 submission_schema.md
2. 是否已经使用 conda 中的 mathmodel 虚拟环境执行代码
3. 是否已经完成题目扫描、题面理解、数据分析、建模求解、代码执行、错误修复、结果校验
4. {{DIRECTION_OUTPUT_DIR}}/code/、{{DIRECTION_OUTPUT_DIR}}/results/、{{DIRECTION_OUTPUT_DIR}}/logs/ 是否都已有有效内容
5. 最终提交结果是否严格符合 submission_schema.md

执行原则：
● 直接开始，不要先输出泛泛计划，不要等我确认。
● 以“产出可运行结果”为优先目标。
● 允许你分步推进，但每一步都要服务于最终 schema 输出。
● 不要生成论文，不要生成 summary.md。
● 现在立即开始执行。

现在开始沿着这个方向推进。
"""


# ---------------------------------------------------------------------------
# 路径与渲染逻辑（复刻 rubric_workflow/services/problem_analysis.py）
# ---------------------------------------------------------------------------
def _safe_slug(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_]+", "_", text.strip().lower()).strip("_")
    return slug or "direction"


def _render_list_block(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


def resolve_problem_dir(problem_dir: str | Path, workspace_root: str | Path | None = None) -> Path:
    raw_path = Path(problem_dir)
    if raw_path.is_absolute():
        return raw_path.resolve()

    workspace = Path(workspace_root).resolve() if workspace_root is not None else Path.cwd().resolve()
    candidate = (workspace / raw_path).resolve()
    if candidate.exists():
        return candidate

    nested_candidate = (workspace / DEFAULT_PROBLEMSET_ROOT / raw_path).resolve()
    if nested_candidate.exists():
        return nested_candidate

    return nested_candidate


def _read_template(template_path: str | Path | None, default_template: str) -> str:
    if template_path is None:
        return default_template
    template_file = Path(template_path)
    return template_file.read_text(encoding="utf-8") if template_file.exists() else default_template


def _render_analysis_prompt(*, problem_dir: Path, output_root: Path, prompt_template_path: str | Path | None) -> str:
    template = _read_template(prompt_template_path, DEFAULT_CLAUDE_PROBLEM_ANALYSIS_TEMPLATE)
    replacements = {
        "PROBLEM_DIR": str(problem_dir),
        "ANALYSIS_OUTPUT_DIR": str(output_root),
        "ANALYSIS_OUTPUT_PATH": str(output_root / "problem_analysis.md"),
    }
    for key, value in replacements.items():
        template = template.replace(f"{{{{{key}}}}}", value)
    return template


def _render_direction_synthesis_prompt(*, problem_dir: Path, output_root: Path, prompt_template_path: str | Path | None) -> str:
    template = _read_template(prompt_template_path, DEFAULT_DIRECTION_SYNTHESIS_TEMPLATE)
    direction_root = output_root / "solution_directions"
    replacements = {
        "PROBLEM_DIR": str(problem_dir),
        "ANALYSIS_OUTPUT_PATH": str(output_root / "problem_analysis.md"),
        "DIRECTION_ROOT": str(direction_root),
        "DIRECTION_MANIFEST_PATH": str(direction_root / "solution_direction_manifest.json"),
        "DIRECTION_OVERVIEW_PATH": str(direction_root / "solution_direction_overview.md"),
    }
    for key, value in replacements.items():
        template = template.replace(f"{{{{{key}}}}}", value)
    return template


def _render_solver_direction_prompt(
    *,
    problem_dir: Path,
    output_root: Path,
    results_root: Path,
    problem_analysis_text: str,
    direction: dict,
    prompt_template_path: str | Path | None,
) -> str:
    template = _read_template(prompt_template_path, DEFAULT_SOLVER_DIRECTION_PROMPT_TEMPLATE)
    direction_id = str(direction["direction_id"])
    direction_output_dir = results_root / f"output_{direction_id}"
    replacements = {
        "PROBLEM_DIR": str(problem_dir),
        "ANALYSIS_OUTPUT_PATH": str(output_root / "problem_analysis.md"),
        "DIRECTION_OUTPUT_DIR": str(direction_output_dir),
        "DIRECTION_ID": direction_id,
        "DIRECTION_LABEL": str(direction["label"]),
        "METHOD_FAMILY": str(direction["method_family"]),
        "DIRECTION_RATIONALE": str(direction["rationale"]),
        "BEST_FOR_BLOCK": _render_list_block(list(direction["best_for"])),
        "CORE_COMMITMENTS_BLOCK": _render_list_block(list(direction["core_commitments"])),
        "SOLVER_FOCUS_BLOCK": _render_list_block(list(direction["solver_focus"])),
        "REQUIRED_EVIDENCE_BLOCK": _render_list_block(list(direction["required_evidence"])),
        "KEY_RISKS_BLOCK": _render_list_block(list(direction["key_risks"])),
        "PROBLEM_ANALYSIS": problem_analysis_text.strip(),
    }
    for key, value in replacements.items():
        template = template.replace(f"{{{{{key}}}}}", value)
    return template


def default_output_root(problem_dir: str | Path) -> Path:
    return Path("runs") / "problem_analysis_prompts" / Path(problem_dir).name


def default_results_root(problem_dir: str | Path) -> Path:
    return DEFAULT_RESULTS_ROOT / Path(problem_dir).name


# ---------------------------------------------------------------------------
# 数据扫描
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

    for md in sorted(problem_dir.glob("*.md")):
        text = md.read_text(encoding="utf-8", errors="replace")
        lines.append(f"\n===== 题面文件 {md.name}（前 200 行）=====")
        lines.extend(text.splitlines()[:200])
        break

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


def _strip_markdown_fence(text: str) -> str:
    text = text.strip()
    fence = re.match(r"^```(?:markdown|md)?\s*\n(.*)\n```\s*$", text, flags=re.DOTALL)
    if fence:
        return fence.group(1).strip()
    return text


def _find_json_block(text: str) -> str | None:
    fence = re.search(r"```(?:json)?\s*\n(.*?)```", text, flags=re.DOTALL)
    if fence:
        return fence.group(1).strip()
    first = text.find("{")
    last = text.rfind("}")
    if first != -1 and last > first:
        return text[first : last + 1].strip()
    return None


def _strip_json_from_text(text: str, json_text: str | None) -> str:
    if json_text:
        text = text.replace(json_text, "")
    text = re.sub(r"```(?:json)?\s*\n.*?```", "", text, flags=re.DOTALL)
    return text.strip()


# ---------------------------------------------------------------------------
# 阶段执行
# ---------------------------------------------------------------------------
def build_problem_analysis_prompt_package(
    *,
    problem_dir: str | Path,
    output_root: str | Path,
    workspace_root: str | Path | None = None,
    prompt_template_path: str | Path | None = None,
) -> dict:
    problem_path = resolve_problem_dir(problem_dir, workspace_root=workspace_root)
    output_path = Path(output_root).resolve()
    prompt_path = output_path / "problem_analysis_claude_input.md"
    analysis_output_path = output_path / "problem_analysis.md"

    stale_files = [
        output_path / "claude_problem_analysis_prompt.md",
        output_path / "problem_analysis_context.json",
        output_path / "problem_analysis_upstream.schema.json",
        output_path / "problem_spec.schema.json",
        output_path / "problem_analysis_upstream.json",
        output_path / "problem_spec.json",
        output_path / "analysis_notes.md",
        output_path / "problem_analysis.json",
    ]

    prompt_text = _render_analysis_prompt(
        problem_dir=problem_path,
        output_root=output_path,
        prompt_template_path=prompt_template_path,
    )

    output_path.mkdir(parents=True, exist_ok=True)
    for stale_file in stale_files:
        if stale_file.exists():
            stale_file.unlink()
    prompt_path.write_text(prompt_text, encoding="utf-8")

    return {
        "problem_dir": str(problem_path),
        "output_root": str(output_path),
        "prompt_path": str(prompt_path),
        "analysis_output_path": str(analysis_output_path),
    }


def build_solution_direction_prompt_package(
    *,
    problem_dir: str | Path,
    output_root: str | Path,
    prompt_template_path: str | Path | None = None,
) -> dict:
    problem_path = resolve_problem_dir(problem_dir)
    output_path = Path(output_root).resolve()
    direction_root = output_path / "solution_directions"
    prompt_path = direction_root / "solution_direction_generator_claude_input.md"

    prompt_text = _render_direction_synthesis_prompt(
        problem_dir=problem_path,
        output_root=output_path,
        prompt_template_path=prompt_template_path,
    )

    direction_root.mkdir(parents=True, exist_ok=True)
    prompt_path.write_text(prompt_text, encoding="utf-8")

    return {
        "direction_root": str(direction_root),
        "direction_prompt_path": str(prompt_path),
        "direction_manifest_path": str(direction_root / "solution_direction_manifest.json"),
        "direction_overview_path": str(direction_root / "solution_direction_overview.md"),
        "direction_prompts_dir": str(direction_root / "prompts"),
    }


def render_solution_direction_prompts(
    *,
    problem_dir: str | Path,
    output_root: str | Path,
    manifest_path: str | Path,
    results_root: str | Path | None = None,
    prompt_template_path: str | Path | None = None,
) -> dict:
    problem_path = resolve_problem_dir(problem_dir)
    output_path = Path(output_root).resolve()
    manifest_file = Path(manifest_path).resolve()
    results_path = Path(results_root).resolve() if results_root else (DEFAULT_RESULTS_ROOT / problem_path.name).resolve()
    direction_root = manifest_file.parent
    prompts_dir = direction_root / "prompts"
    prompts_dir.mkdir(parents=True, exist_ok=True)
    results_path.mkdir(parents=True, exist_ok=True)

    analysis_path = output_path / "problem_analysis.md"
    analysis_text = analysis_path.read_text(encoding="utf-8")
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    directions = manifest.get("directions", [])
    if not isinstance(directions, list) or not directions:
        raise ValueError(f"No directions found in manifest: {manifest_file}")

    prompt_files: list[dict[str, str]] = []
    overview_lines = [
        "# 解法方向 Prompt 总览",
        "",
        f"- problem_dir: `{problem_path}`",
        f"- problem_analysis: `{analysis_path}`",
        f"- manifest: `{manifest_file}`",
        "",
    ]

    for index, raw_direction in enumerate(directions, start=1):
        direction = dict(raw_direction)
        required_keys = {
            "direction_id",
            "label",
            "method_family",
            "rationale",
            "best_for",
            "core_commitments",
            "solver_focus",
            "required_evidence",
            "key_risks",
        }
        missing = sorted(required_keys - set(direction))
        if missing:
            raise ValueError(f"Direction missing keys {missing}: {direction}")

        direction_id = _safe_slug(str(direction["direction_id"]))
        direction["direction_id"] = direction_id
        prompt_text = _render_solver_direction_prompt(
            problem_dir=problem_path,
            output_root=output_path,
            results_root=results_path,
            problem_analysis_text=analysis_text,
            direction=direction,
            prompt_template_path=prompt_template_path,
        )
        prompt_file = prompts_dir / f"{index:02d}_{direction_id}.md"
        prompt_file.write_text(prompt_text, encoding="utf-8")
        prompt_files.append(
            {
                "direction_id": direction_id,
                "label": str(direction["label"]),
                "method_family": str(direction["method_family"]),
                "prompt_path": str(prompt_file),
                "output_dir": str(results_path / f"output_{direction_id}"),
            }
        )
        overview_lines.extend(
            [
                f"## {index:02d}. {direction['label']}",
                "",
                f"- direction_id: `{direction_id}`",
                f"- method_family: `{direction['method_family']}`",
                f"- prompt_path: `{prompt_file}`",
                f"- output_dir: `{results_path / f'output_{direction_id}'}`",
                "",
            ]
        )

    overview_path = direction_root / "solution_direction_prompt_overview.md"
    overview_path.write_text("\n".join(overview_lines).strip() + "\n", encoding="utf-8")

    return {
        "direction_root": str(direction_root),
        "direction_prompts_dir": str(prompts_dir),
        "direction_prompt_overview_path": str(overview_path),
        "prompt_files": prompt_files,
    }


def run_analysis_stage(
    *,
    problem_path: Path,
    output_root: Path,
    analysis_output_path: Path,
    api_args: argparse.Namespace,
) -> None:
    data_summary = scan_problem_dir(problem_path)
    system_prompt = (
        "你是数学建模问题分析专家。你的输出必须是完整、可直接保存为 Markdown 的问题分析报告。"
        "只输出 Markdown 正文，不要用代码块包裹整个报告。"
        "不要开始求解，不要写代码，不要给最终方案，不要把某一种算法说成唯一正确路线。"
    )
    prompt_text = output_root.joinpath("problem_analysis_claude_input.md").read_text(encoding="utf-8")
    user_prompt = (
        f"{prompt_text}\n\n"
        f"[自动扫描的题目目录与数据摘要]\n{data_summary}\n\n"
        "请现在输出完整的 problem_analysis.md 内容（Markdown 全文）。"
        "内容应包含：题目背景、子问题拆解、输入输出、显式约束、隐式约束、关键术语、风险点与歧义点、潜在解答方向（点到为止）。"
    )
    print(f"[api] analysis stage: calling {api_args.model} @ {api_args.base_url} ...")
    content = call_chat_api(
        api_key=api_args.api_key,
        base_url=api_args.base_url,
        model=api_args.model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=api_args.max_tokens,
        temperature=api_args.temperature,
    )
    content = _strip_markdown_fence(content)
    analysis_output_path.write_text(content + "\n", encoding="utf-8")
    print(f"[ok] 已写入分析报告: {analysis_output_path} ({len(content)} chars)")


def run_direction_stage(
    *,
    problem_path: Path,
    output_root: Path,
    analysis_output_path: Path,
    direction_summary: dict,
    api_args: argparse.Namespace,
) -> None:
    direction_prompt_path = Path(direction_summary["direction_prompt_path"])
    manifest_path = Path(direction_summary["direction_manifest_path"])
    overview_path = Path(direction_summary["direction_overview_path"])

    data_summary = scan_problem_dir(problem_path)
    analysis_text = analysis_output_path.read_text(encoding="utf-8")
    prompt_text = direction_prompt_path.read_text(encoding="utf-8")

    system_prompt = (
        "你是数学建模解法方向设计专家。你必须严格输出两部分："
        "第一部分是一个 ```json 代码块，包含符合要求的 JSON 对象；"
        "第二部分是 Markdown 总览正文。JSON 必须可被 json.loads 解析。"
        "JSON 字符串内容中不要使用 ASCII 双引号。"
    )
    user_prompt = (
        f"{prompt_text}\n\n"
        f"[自动扫描的题目目录与数据摘要]\n{data_summary}\n\n"
        f"[已有题目分析全文]\n{analysis_text}\n\n"
        "请严格按照输入信息中的 JSON 格式要求，先输出 ```json 代码块，再输出 Markdown 总览。"
    )

    print(f"[api] direction stage: calling {api_args.model} @ {api_args.base_url} ...")
    content = call_chat_api(
        api_key=api_args.api_key,
        base_url=api_args.base_url,
        model=api_args.model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=api_args.max_tokens,
        temperature=api_args.temperature,
    )

    json_text = _find_json_block(content)
    manifest = None
    if json_text is None:
        raise RuntimeError("API 输出中未找到 JSON 块。")

    try:
        manifest = json.loads(json_text)
    except json.JSONDecodeError as exc:
        retry_prompt = (
            f"你上一次输出的 JSON 无法解析（{exc}）。请重新只输出一个合法 JSON 对象，"
            "用 ```json 代码块包裹。不要输出任何其他内容。"
        )
        retry_content = call_chat_api(
            api_key=api_args.api_key,
            base_url=api_args.base_url,
            model=api_args.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"{prompt_text}\n\n{retry_prompt}"},
            ],
            max_tokens=api_args.max_tokens,
            temperature=0.0,
        )
        json_text = _find_json_block(retry_content)
        if json_text is None:
            raise RuntimeError(f"API 重试输出中仍未找到 JSON 块: {retry_content[:500]}")
        try:
            manifest = json.loads(json_text)
        except json.JSONDecodeError:
            raise RuntimeError(f"API 重试输出 JSON 仍无法解析: {json_text[:500]}")

    if not isinstance(manifest, dict) or not isinstance(manifest.get("directions"), list):
        raise RuntimeError("manifest JSON 结构不正确（需要包含 directions 列表）。")

    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    overview_md = _strip_json_from_text(content, json_text)
    if len(overview_md) < 120:
        overview_md = (
            "# 解法方向总览\n\n"
            + "\n\n".join(
                f"## {d.get('label', d.get('direction_id', '方向'))}\n\n"
                f"- method_family: {d.get('method_family', '')}\n"
                f"- rationale: {d.get('rationale', '')}\n"
                for d in manifest["directions"]
            )
        )
    overview_path.write_text(overview_md + "\n", encoding="utf-8")
    print(f"[ok] 已写入方向清单: {manifest_path}（{len(manifest['directions'])} 个方向）")
    print(f"[ok] 已写入方向总览: {overview_path}")


# ---------------------------------------------------------------------------
# 主流程（复刻 problem_analysis_prompt.main 的执行顺序）
# ---------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(description="纯 Python 版 problem_analysis_prompt 工作流（API 后端）")
    parser.add_argument("--problem-dir", required=True)
    parser.add_argument("--workspace-root", default=None)
    parser.add_argument("--output-root", default=None, help="缺省为 runs/problem_analysis_prompts/<problem_dir_name>")
    parser.add_argument("--prompt-template", default="configs/prompts/problem_analysis_claude.txt")
    parser.add_argument("--direction-prompt-template", default="configs/prompts/solution_direction_generator_claude.txt")
    parser.add_argument("--solver-direction-template", default="configs/prompts/solver_direction_prompt.txt")
    parser.add_argument("--results-root", default=None)
    parser.add_argument("--prompt-only", action="store_true", help="只生成两个 prompt 文件，不调用 API")
    parser.add_argument("--analysis-only", action="store_true", help="只生成 problem_analysis.md")
    parser.add_argument("--force-analysis", action="store_true", help="覆盖已有的 problem_analysis.md")
    parser.add_argument("--api-key", default=None)
    parser.add_argument("--base-url", default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--llm-config", default=None, help="缺省为 ./private/llm_config.json")
    parser.add_argument("--llm-profile", default="deepseek_reasoner")
    parser.add_argument("--max-tokens", type=int, default=20000)
    parser.add_argument("--temperature", type=float, default=0.2)
    args = parser.parse_args()

    llm = load_llm_profile(args.llm_config, args.llm_profile)
    args.api_key = args.api_key or llm["api_key"]
    args.base_url = args.base_url or llm["base_url"]
    args.model = args.model or llm["model"]

    problem_path = resolve_problem_dir(args.problem_dir, workspace_root=args.workspace_root)
    if not problem_path.exists():
        print(f"[error] 题目目录不存在: {problem_path}", file=sys.stderr)
        return 1

    output_root = Path(args.output_root).resolve() if args.output_root else default_output_root(args.problem_dir).resolve()
    results_root = Path(args.results_root).resolve() if args.results_root else default_results_root(args.problem_dir).resolve()

    # 1) 构建分析 prompt 包
    summary = build_problem_analysis_prompt_package(
        problem_dir=args.problem_dir,
        output_root=output_root,
        workspace_root=args.workspace_root,
        prompt_template_path=args.prompt_template,
    )
    analysis_output_path = Path(summary["analysis_output_path"]).resolve()

    # 2) 构建方向合成 prompt 包
    direction_summary = build_solution_direction_prompt_package(
        problem_dir=args.problem_dir,
        output_root=output_root,
        prompt_template_path=args.direction_prompt_template,
    )

    if args.prompt_only:
        print({**summary, **direction_summary})
        return 0

    # 3) analysis 阶段
    analysis_exists = analysis_output_path.exists() and not args.force_analysis
    if analysis_exists:
        print(f"[skip] analysis stage: 已存在 {analysis_output_path}")
    else:
        run_analysis_stage(
            problem_path=problem_path,
            output_root=output_root,
            analysis_output_path=analysis_output_path,
            api_args=args,
        )

    if args.analysis_only:
        print(
            {
                **summary,
                **direction_summary,
                "analysis_skipped": analysis_exists,
                "direction_generation_skipped": True,
            }
        )
        return 0

    # 4) direction 合成阶段
    run_direction_stage(
        problem_path=problem_path,
        output_root=output_root,
        analysis_output_path=analysis_output_path,
        direction_summary=direction_summary,
        api_args=args,
    )

    # 5) 渲染各方向 solver prompts
    rendered_summary = render_solution_direction_prompts(
        problem_dir=args.problem_dir,
        output_root=output_root,
        manifest_path=direction_summary["direction_manifest_path"],
        results_root=results_root,
        prompt_template_path=args.solver_direction_template,
    )

    print(
        {
            **summary,
            **direction_summary,
            **rendered_summary,
            "analysis_skipped": analysis_exists,
        }
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
