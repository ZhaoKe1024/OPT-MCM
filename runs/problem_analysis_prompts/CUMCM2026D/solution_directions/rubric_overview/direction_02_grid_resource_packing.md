# 时频栅格占用与最大可放置块模型

- `branch_id`: `direction_02_grid_resource_packing`
- `rubric_id`: `direction_02_grid_resource_packing_coarse_rubric_v1`
- `method_family`: `离散资源网格/二维矩形打包`
- `source_prompt`: `C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\problem_analysis_prompts\CUMCM2026D\solution_directions\prompts\02_direction_02_grid_resource_packing.md`

## D1 离散时频资源建模与周期展开

- weight: 0.2

### D1_C1 区间解析与半开半闭栅格化

Criterion description is missing.

- full_score: 8.0
- scoring_guidance: 正确解析附件1中的频段区间和时间区间，严格按 [a,b) 半开半闭语义转换为整数栅格边界；若在边界点误判、解析失败或未说明量纲则扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### D1_C2 全局资源窗口与频段边界定义

Criterion description is missing.

- full_score: 7.0
- scoring_guidance: 明确频段范围 0-99 或 1-100 等100个离散频段，定义有限时间窗口，如附件1最早开始至最晚结束加少量缓冲，并说明不增加时频资源的解释；窗口或频段边界含糊、导致问题3无上界则扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### D1_C3 周期计划展开与占用标记

Criterion description is missing.

- full_score: 5.0
- scoring_guidance: 将每个计划的多次使用按首次时间、间隔时长和使用次数展开，并在时频占用矩阵、差分表或扫描线中标记；展开遗漏、重复占用标记错误或复杂度不可扩展则扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## D2 问题1冲突检测与交叉验证

- weight: 0.2

### D2_C1 唯一冲突对枚举

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 对计划对检查频段重叠和任一真实占用时间重叠，输出唯一冲突装备对；重复记录、遗漏多次占用冲突或设备编号归一化错误则扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### D2_C2 栅格检测与枚举一致性

Criterion description is missing.

- full_score: 8.0
- scoring_guidance: 用独立枚举或直接区间比较校验网格占用法的冲突检测结果，记录冲突对数量和差异；没有一致性证据或存在未解释差异则扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## D3 问题2与问题4资源扫描消解

- weight: 0.2

### D3_C1 调整行为与约束建模

Criterion description is missing.

- full_score: 9.0
- scoring_guidance: 明确频段平移限制、时间平移限制、频段范围边界、时间非负性以及一个计划只调整一个参数或撤销等约束；缺失边界约束或目标层次不清则扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### D3_C2 可执行消解启发式与占用反馈

Criterion description is missing.

- full_score: 8.0
- scoring_guidance: 提供基于时频占用网格的贪心、扫描、修复或混合整数规划等可复现代码，按 A/B/C 优先级和撤销或调整数形成可行无冲突方案；只要方案满足约束且报告说明即可，不绑定具体算法。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### D3_C3 问题4间隔调整与歧义处理

Criterion description is missing.

- full_score: 5.0
- scoring_guidance: 对问题4允许部分C类调整间隔时长不超过限制，并说明是否仍保持一个计划只改一个参数的假设；未定义可选C类范围或未校验间隔调整后的全部周期占用则扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## D4 问题3最大新增C类矩形打包

- weight: 0.2

### D4_C1 新增C类块可行尺寸与单次假设

Criterion description is missing.

- full_score: 8.0
- scoring_guidance: 明确新增C类按单次占用处理，定义可选频段宽度和时间长度以及不超过100频段和时间窗口的可行集合；未解释 result3 缺少间隔或次数字段的模板口径则扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### D4_C2 最大可放置矩形搜索

Criterion description is missing.

- full_score: 10.0
- scoring_guidance: 在空闲时频网格中搜索最多互不重叠的C类矩形，采用贪心填充加回溯、分支限界、动态规划、整数规划或等价精确或近似方法并给出可复现代码；只提供一个未经验证的估计数则扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### D4_C3 资源利用与敏感性证据

Criterion description is missing.

- full_score: 7.0
- scoring_guidance: 报告新增数量、资源利用率、剩余空闲栅格统计，并对时间窗口扩展量做敏感性分析；缺少利用率统计或窗口依赖说明则扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

## D5 交付规范与可复现性

- weight: 0.2

### D5_C1 模板与schema合规

Criterion description is missing.

- full_score: 9.0
- scoring_guidance: 严格按 submission_schema 和 result1、result2、result3、result4 模板输出，字段类型、命名和区间字符串格式正确；文件缺失、字段错位或结果不可导入模板则扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None

### D5_C2 代码、日志与报告证据

Criterion description is missing.

- full_score: 6.0
- scoring_guidance: 在 code、logs、results 目录保留可运行代码和关键日志，solution_report.md 记录假设、方法、验证证据和限制；仅有结果无过程文件则扣分。
- required_evidence: None
- acceptable_variants: None
- failure_modes: None
