# 数学建模多方向解法设计任务

你现在已经完成了题目分析。不要重新做题目分析，也不要直接开始完整求解。你的任务是基于现有题目分析，为后续并行 solver 设计一组“真正有区分度的解答方向”。

输入信息：
- 题目目录：C:\Users\culle\Documents\PythonProjects\OPT-MCM\dataset\CUMCM2026D
- 已有题目分析：C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\problem_analysis_prompts\CUMCM2026D\problem_analysis.md
- 方向输出目录：C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\problem_analysis_prompts\CUMCM2026D\solution_directions
- 方向清单 JSON：C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\problem_analysis_prompts\CUMCM2026D\solution_directions\solution_direction_manifest.json
- 方向总览 Markdown：C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\problem_analysis_prompts\CUMCM2026D\solution_directions\solution_direction_overview.md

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
1. 写一个 JSON 文件到 C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\problem_analysis_prompts\CUMCM2026D\solution_directions\solution_direction_manifest.json
2. 写一个 Markdown 总览到 C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\problem_analysis_prompts\CUMCM2026D\solution_directions\solution_direction_overview.md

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
