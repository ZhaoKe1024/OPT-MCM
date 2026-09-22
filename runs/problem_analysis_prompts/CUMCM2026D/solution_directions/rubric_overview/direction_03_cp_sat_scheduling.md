# 约束规划与离散时间调度模型

- `branch_id`: `direction_03_cp_sat_scheduling`
- `rubric_id`: `direction_03_cp_sat_scheduling_initial`
- `method_family`: `CP-SAT/约束满足`
- `source_prompt`: `C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\problem_analysis_prompts\CUMCM2026D\solution_directions\prompts\03_direction_03_cp_sat_scheduling.md`

## D1 任务边界与数据合规

- weight: 0.2

### D1C1 submission_schema 与最终交付物合规

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 读取并转化 submission_schema.md 为可执行验收项，严格按模板生成 result1 至 result4 和必要提交文件。缺失字段、错误命名、错误路径、格式不符或使用自定义结构替代正式输出会扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### D1C2 数据解析与问题口径固定

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 正确解析附件1中的频段区间、时间区间、间隔时长、使用次数和类别前缀，固定半开区间、重复占用展开、频段边界、时间非负以及问题3时间窗口等口径。半开区间误判、口径未说明或越界未处理会扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## D2 约束规划模型构建

- weight: 0.2

### D2C1 CP-SAT离散时间调度建模

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 用CP-SAT或等效约束满足/离散优化模型表达每个计划的频段区间、首次时间区间、重复占用、半开区间互斥、可选平移、可选撤销和问题4间隔调整等调度结构。仅命名CP-SAT但未形成可求解模型不能获得该分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### D2C2 约束覆盖与边界处理

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 模型需覆盖半开区间不重叠、100频段边界、时间非负、频段平移不超过10个Δf、时间平移不超过5个Δt、频段占用宽度保持、重复占用全局互斥，以及问题4中C类间隔调整不超过10个Δt。漏掉关键约束、允许越界或改变频段宽度会扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### D2C3 目标层级与问题3新增任务建模

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 建立最小撤销、最小调整、高优先级惩罚、最小平移幅度等分层或加权目标，并明确问题3新增C类任务的决策变量、单次或重复占用假设、时间窗口边界以及最大化新增数量目标。目标不可解释、层级混乱或问题3无边界处理会扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## D3 代码执行与产物管理

- weight: 0.2

### D3C1 代码可运行性、环境与可复现性

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 使用 conda 中的 mathmodel 虚拟环境执行，正式代码保存在 code/ 目录，路径稳健且关键步骤脚本化。代码不可运行、依赖缺失、路径硬编码错误或无法复现会扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### D3C2 日志与中间产物管理

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: logs/ 保留运行日志、报错日志和调试记录，results/ 保存中间 csv、json、结果表格、关键统计和验证输出。日志缺失、中间结果无法追溯或关键输出未落盘会扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## D4 验证与诊断证据

- weight: 0.2

### D4C1 小规模校验与整体可行性验证

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 与简单枚举小规模或MILP/独立程序结果对比，证明CP模型可接受；对问题2和问题4的最终方案做无冲突、边界、半开区间和单参数调整等校验。仅给出求解器输出而没有验证证据会扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### D4C2 求解器诊断与目标权衡说明

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 记录CP求解时间、变量数、约束数，给出不同目标权重或层级下的目标值、撤销数、调整数和优先级影响，说明权重设置对解的影响。缺少诊断、未给出权衡证据或目标值不可解释会扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## D5 报告与证据可评估性

- weight: 0.2

### D5C1 solution_report 完整性与可读性

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 在 results/solution_report.md 中完整给出建模假设、CP-SAT模型结构、求解结果、验证证据、目标权衡和局限性，不写成论文但需足够支撑后续 rubric 评估。报告缺失、只有提纲或摘要、关键结果未放入该报告会扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None
