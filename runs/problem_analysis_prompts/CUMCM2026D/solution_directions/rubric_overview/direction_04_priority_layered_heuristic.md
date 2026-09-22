# 优先级硬分层与两阶段消解

- `branch_id`: `direction_04_priority_layered_heuristic`
- `rubric_id`: `direction_04_priority_layered_heuristic_coarse_rubric_v1`
- `method_family`: `分层优先级/阶段式启发式`
- `source_prompt`: `C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\problem_analysis_prompts\CUMCM2026D\solution_directions\prompts\04_direction_04_priority_layered_heuristic.md`

## d1_task_compliance Dimension 1

- weight: 0.15

### d1_c1_schema_template Criterion 1

Criterion description is missing.

- full_score: 100.0
- scoring_guidance: 完全遵守 submission_schema.md 的字段、命名、路径和文件结构可获满分；缺少最终提交文件、漏填模板列、结果文件路径错误或报告入口不符会按项扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### d1_c2_assumptions_documented Criterion 2

Criterion description is missing.

- full_score: 100.0
- scoring_guidance: 明确说明类别识别、时间窗口、半开半闭区间、单参数调整、保留数量统计口径等假设可得高分；假设缺失、前后矛盾或与题面模板不一致会扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## d2_priority_layer_formulation Dimension 2

- weight: 0.25

### d2_c1_priority_hard_constraints Criterion 1

Criterion description is missing.

- full_score: 100.0
- scoring_guidance: 将 A/B/C 优先级转成显式阶段顺序：先保护 A，优先调整或撤销 B/C，仅在必要时极小调整 A；等价的局部贪心、约束求解或阶段内搜索均可得分。若优先级被忽略、主观加权或未证明 A 调整必要性则扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### d2_c2_stagewise_conflict_graph Criterion 2

Criterion description is missing.

- full_score: 100.0
- scoring_guidance: 按冲突边涉及的最高优先级分组，先处理含 A 冲突，再 B/C，最后 C 内部，且先撤销非必要低优先级计划再调整低优先级最后动高优先级可获满分；采用扁平一次消解、无阶段划分或无冲突边证据会扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## d3_conflict_detection Dimension 3

- weight: 0.2

### d3_c1_repeat_expansion_intervals Criterion 1

Criterion description is missing.

- full_score: 100.0
- scoring_guidance: 对每个计划按使用次数完整展开实际占用时间，频段与时间均使用半开半闭区间判断，且冲突对去重可得高分；忽略重复使用、边界误判或重复记录冲突对会扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### d3_c2_result1_baseline Criterion 2

Criterion description is missing.

- full_score: 100.0
- scoring_guidance: result1 由原始数据检测得到并能与后续问题 2/4 的冲突基线一致，同时给出 A/B/C 统计和冲突总数可获满分；结果文件与报告统计不一致、缺失数量或无法复现会扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## d4_feasible_resolution Dimension 4

- weight: 0.25

### d4_c1_problem2_stage_feasible Criterion 1

Criterion description is missing.

- full_score: 100.0
- scoring_guidance: result2 整体无冲突、频段平移不超过 10 个单位、时间平移不超过 5 个单位，且每个计划只选择一个参数调整或撤销，低优先级先被调整或撤销可获满分；存在越界、同时改多参数、未消除冲突或高优先级被无必要调整会扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### d4_c2_problem4_c_interval_layer Criterion 2

Criterion description is missing.

- full_score: 100.0
- scoring_guidance: 仅在低优先级阶段允许 C 类调整间隔，间隔变化不超过 10 个单位，仍满足单参数或撤销，且 result4 经整体冲突验证可获满分；等价启发式搜索可用。若 C 类同时改多参数、间隔超限或破坏分层规则会扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### d4_c3_problem3_c_addition Criterion 3

Criterion description is missing.

- full_score: 100.0
- scoring_guidance: 明确资源边界并仅使用剩余时频资源，新增 C 类计划彼此及与已有无冲突结果均无冲突，且 result3 模板字段正确可获满分；未定义资源边界、新增计划冲突或模板不符会扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## d5_evidence_reproducibility Dimension 5

- weight: 0.15

### d5_c1_stage_evidence_priority_preservation Criterion 1

Criterion description is missing.

- full_score: 100.0
- scoring_guidance: 报告和日志给出每阶段处理前后冲突边数量、A/B/C 类别保留/调整/撤销统计，以及 A 类调整必要性和最小幅度证据可获满分；只有最终结果缺少中间阶段轨迹或统计证据会扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### d5_c2_comparison_reproducibility Criterion 2

Criterion description is missing.

- full_score: 100.0
- scoring_guidance: solution_report.md 比较分层策略与软加权或精确基准在撤销数、调整数、高优先级保持上的差异，且 code/results/logs 中有可运行代码、中间结果和日志可获满分；缺少对比、日志或复现路径会扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None
