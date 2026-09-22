# 多目标元启发式搜索与Pareto方案生成

- `branch_id`: `direction_05_metaheuristic_multiobjective`
- `rubric_id`: `direction_05_metaheuristic_multiobjective_coarse_rubric_v1`
- `method_family`: `遗传/模拟退火/禁忌搜索`
- `source_prompt`: `C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\problem_analysis_prompts\CUMCM2026D\solution_directions\prompts\05_direction_05_metaheuristic_multiobjective.md`

## D1 建模与离散状态编码质量

- weight: 0.2

### D1C1 决策编码覆盖调整、撤销与问题4间隔调整

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 得分点：每个计划被表示为离散决策状态，覆盖不调整、频段平移、时间平移、撤销，且平移量为整数或离散单位；问题4编码中增加C类间隔时长调整状态。失分点：只编码单一调整方式，或问题4缺少间隔调整变量，或使用连续但未离散化的平移量。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### D1C2 多目标公式化与假设说明

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 得分点：目标被分解为冲突惩罚或冲突数、撤销数、调整计划数、优先级破坏度、调整幅度等，且假设如时间窗口、类别识别、保留数量口径被记录并保持一致。失分点：只给出一个不透明加权标量，或关键目标未进入公式化，或权重和假设未说明。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## D2 冲突检测与可行性处理

- weight: 0.22

### D2C1 完整冲突检测与硬约束检查

Criterion description is missing.

- full_score: 12.0
- scoring_guidance: 得分点：展开每个计划的所有重复占用区间，使用半开半闭区间语义进行频段与时间交叠判断，并检查频段0到100、时间非负、最大平移10/5、问题4间隔差不超过10等硬约束。失分点：忽略重复占用、边界误判、未检查频段或时间可行范围、未执行问题4间隔差约束。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### D2C2 修复或惩罚后的最终解可行性

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 得分点：不可行候选被修复算子修正或被明显惩罚，最终提交的方案可被验证为整体无冲突且满足每个计划只能调整一个参数或撤销。失分点：仅依赖目标函数声称可行，或最终输出仍存在冲突、一个计划被同时调整多个参数。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## D3 多目标元启发式执行与Pareto证据

- weight: 0.26

### D3C1 Pareto非支配集生成与稳定性

Criterion description is missing.

- full_score: 14.0
- scoring_guidance: 得分点：求解器保留并输出问题2和问题4的Pareto非支配解集，覆盖不同目标权衡；运行多次随机种子或重复实验，并报告解集稳定性、前沿规模和目标分布。失分点：搜索前就固定单一权重，或只报告一个最优解，或未提供多次运行证据。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### D3C2 离散邻域算子与问题4组合搜索

Criterion description is missing.

- full_score: 12.0
- scoring_guidance: 得分点：遗传、模拟退火、禁忌搜索或混合算子适合离散状态向量，包含频段平移、时间平移、撤销和问题4 C类间隔调整邻域，且有扰动、修复或局部搜索机制。失分点：只是随机采样而无搜索算子，或未处理问题4的C类间隔调整组合搜索，或邻域设计无法探索可行区域。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## D4 验证与对比证据

- weight: 0.18

### D4C1 收敛图与重复运行统计

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 得分点：提供收敛图或目标值轨迹，以及多次运行的统计摘要，能支持解集稳定性和搜索充分性。失分点：只报告一个最终目标值，无收敛曲线、无多次运行统计，或统计结果无法说明随机波动。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### D4C2 与精确或参考解的小规模对比

Criterion description is missing.

- full_score: 8.0
- scoring_guidance: 得分点：在较小数据或简化场景上，与MILP、CP、穷举或明确基线解比较目标值、可行性、运行时间和差距，并说明元启发式解的相对质量。失分点：没有对比实验，或对比仅停留在定性描述，未提供数值差距或可行性差异。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## D5 交付合规与最终方案选择

- weight: 0.14

### D5C1 最终文件与报告符合提交模板

Criterion description is missing.

- full_score: 8.0
- scoring_guidance: 得分点：输出文件和字段严格符合submission_schema，结果报告包含Pareto前沿上的代表性方案、消解统计、目标权衡，并说明从非支配集中选出一个最终方案的准则。失分点：缺少模板字段，或只给出Pareto前沿但没有确定最终提交方案，或报告缺少用于评估的关键统计。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### D5C2 代码、日志与中间产物可复现

Criterion description is missing.

- full_score: 6.0
- scoring_guidance: 得分点：code目录、results目录、logs目录均有有效内容，代码可在mathmodel虚拟环境中运行，报告引用的文件真实存在且路径可追溯。失分点：缺少日志或中间产物，代码无法复现，或报告引用路径与实际文件不一致。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None
