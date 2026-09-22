# 冲突图与混合整数规划集中消解

- `branch_id`: `direction_01_milp_conflict_graph`
- `rubric_id`: `direction_01_milp_conflict_graph`
- `method_family`: `MILP/冲突图精确优化`
- `source_prompt`: `C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\problem_analysis_prompts\CUMCM2026D\solution_directions\prompts\01_direction_01_milp_conflict_graph.md`

## formulation Dimension 1

- weight: 0.26

### formulation_expansion Criterion 1

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 应完整展开每个计划的多次重复占用，并用可验证的离散决策变量表达保持、频段平移、时间平移、撤销等状态；若采用MILP、约束规划或等价组合优化模型均可得分，关键看状态是否完整、冲突图是否覆盖所有重复时段。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### formulation_objective Criterion 2

Criterion description is missing.

- full_score: 8.0
- scoring_guidance: 目标应体现撤销数量优先于调整计划数，再优先于A/B/C类别惩罚，最后最小化平移幅度；平移量应取整数倍Δf或Δt。仅使用主观加权且未说明层级、量纲或等价处理时扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## constraints Dimension 2

- weight: 0.24

### constraints_resource Criterion 1

Criterion description is missing.

- full_score: 8.0
- scoring_guidance: 频段平移后应保持在0到100频段内，时间平移后所有重复占用非负；全局时间窗口和问题3中不增加时频资源的解释应被明确记录。若边界约束遗漏或窗口假设不可复现则扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### constraints_one_adjustment Criterion 2

Criterion description is missing.

- full_score: 8.0
- scoring_guidance: 每个计划只能选择频段平移、时间平移、撤销中的一种；问题4中仅允许的C类计划可调整间隔，且调整后间隔与原间隔差异不超过10Δt。违反单调整规则或遗漏间隔幅度限制时扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## validation Dimension 3

- weight: 0.2

### validation_exhaustive Criterion 1

Criterion description is missing.

- full_score: 8.0
- scoring_guidance: 应证明所有重复时段展开后的冲突检测与穷举检测一致，并按模板对同一计划对去重记录；漏检边界相接区间、多时段重复记录或检测口径不一致时扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### validation_residual Criterion 2

Criterion description is missing.

- full_score: 8.0
- scoring_guidance: 问题2和问题4的最终方案应在所有计划的所有重复占用上重新做两两冲突检测，而不是只验证原始冲突对；能给出零残留冲突证据并说明检测过程得高分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## optimization_evidence Dimension 4

- weight: 0.16

### optimization_solver Criterion 1

Criterion description is missing.

- full_score: 8.0
- scoring_guidance: 应给出最优性间隙、求解时间、求解状态以及不同权重或层级设置下的关键结果对比；只有最终方案而无求解过程证据会扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### optimization_issue3 Criterion 2

Criterion description is missing.

- full_score: 6.0
- scoring_guidance: 新增C类计划应在已固定的时频窗口内与问题2结果共同无冲突，并说明新增计划的格式假设；若时间窗口无上界导致数量不可解释或未记录假设则扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## deliverable Dimension 5

- weight: 0.14

### deliverable_schema Criterion 1

Criterion description is missing.

- full_score: 7.0
- scoring_guidance: 最终提交应严格匹配submission_schema.md的字段、命名和文件要求，并维护results/solution_report.md作为可读报告；缺字段、错命名或报告只有提纲时扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### deliverable_repro Criterion 2

Criterion description is missing.

- full_score: 5.0
- scoring_guidance: code/、logs/、results/应有有效内容，代码可在mathmodel环境复跑，日志记录关键假设、异常和运行参数；脚本不可运行或中间数据缺失时扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None
