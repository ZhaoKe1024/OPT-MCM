# 多场景消歧与鲁棒边界分析

- `branch_id`: `direction_06_scenario_robustness_analysis`
- `rubric_id`: `direction_06_scenario_robustness_analysis_coarse_rubric_v1`
- `method_family`: `场景分析/敏感性分析`
- `source_prompt`: `C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\problem_analysis_prompts\CUMCM2026D\solution_directions\prompts\06_direction_06_scenario_robustness_analysis.md`

## ambiguity_and_scenario_definition Dimension 1

- weight: 0.22

### key_ambiguity_coverage 关键歧义覆盖

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 应明确识别题面主要歧义，包括全局时间窗口、问题3新增计划完整参数、表1保留数量口径、问题4部分C类范围；识别不全或未说明对结果的影响扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### scenario_defensibility 场景可辩护性

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 每个关键歧义至少定义两个可辩护解释，并给出可执行参数化规则；只给主观判断或缺乏明确场景配置扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## scenario_modeling_execution Dimension 2

- weight: 0.28

### scenario_implementation_completeness 场景实现完整性

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 每个场景下完成冲突检测、冲突消解、最大新增数量和间隔调整等核心任务，缺失任一场景的主要结果扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### code_and_artifact_reproducibility 代码与中间产物可复现性

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 场景参数可通过配置或脚本复现，运行日志、中间表、结果文件保留在指定目录；路径混乱或无法复现扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## scenario_comparison_evidence Dimension 3

- weight: 0.22

### cross_scenario_metric_comparison 跨场景指标比较

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 提供至少3个典型场景的表1统计、撤销数、调整数、最大新增C类数量等对比；场景不足或指标不完整扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### sensitivity_evidence 敏感性图表或表

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 给出最大新增数量随全局时间窗口扩展等敏感性变化表或图，说明变化方向；缺少敏感性证据或未解释趋势扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## validation_and_consistency Dimension 4

- weight: 0.16

### constraint_and_conflict_validation 约束与冲突校验

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 对每个场景校验所有输出计划整体无冲突、调整幅度和间隔幅度满足边界、半开半闭区间语义正确；未校验或存在明显违反约束扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### template_field_compliance 模板与字段一致性

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 最终结果文件的字段、命名、sheet结构和submission_schema要求一致；模板缺失或字段错误扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## main_scenario_selection_report Dimension 5

- weight: 0.12

### main_scenario_rationale 主场景决策理由

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 明确选定主提交场景，并基于鲁棒性、保守性、模板约束或风险控制说明理由；无理由或与证据矛盾扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### robust_conclusion_and_report_readability 鲁棒结论与报告可读性

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 在solution_report中区分哪些结论跨场景稳定、哪些依赖解释，并说明对最终提交结果的影响；只呈现单一解或未说明场景依赖扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None
