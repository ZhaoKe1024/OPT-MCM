# 评估细则库统计（runs-国赛 / runs-研赛）

统计对象：`runs-国赛/results/<题目>/output_*/claude_automation/round_<max>/refined_rubric.json` 以及 `runs-研赛` 对应目录；配套的题级聚合文件 `aggregated_refined_rubric.json` / `aggregated_refined_rubric_mapping.json`。

> 实测路径比原描述多一层 `evaluation/`：`output_*/claude_automation/round_XX/evaluation/refined_rubric.json`。`<max>` 取该分支中**实际存在 refined_rubric.json 的最大轮次**（已核对：不存在“最大轮次缺文件、更早轮次有文件”的情况）。

## 统计口径

| 指标 | 定义 |
| --- | --- |
| family | 题级 `aggregated_refined_rubric_mapping.json` 中 `families` 的条数；`sum` 为可加和家族，`or_group` 为互斥路线家族 |
| 维度 | 精炼前每个方向 rubric（`problem_analysis_prompts/<题目>/solution_directions/rubrics/*.json` 的 `dimensions`）去重后的维度槽位数；4 维骨架为 建模设定 / 求解正确性 / 验证 / 输出合规 |
| criteria | 分两列：**精炼 criteria** = 所有 `output_*` 最终轮 refined_rubric.json 的 criteria 条数之和；**聚合 criteria** = 题级 `aggregated_refined_rubric.json` 的 criteria 条数 |

说明：refined_rubric.json 本身是扁平 criteria 列表，不含 family / dimension 字段；family 只存在于题级聚合 mapping，维度只存在于精炼前的方向 rubric，因此三者来自不同层的文件。

## 总体汇总

| 指标 | 国赛（22 题） | 研赛（14 题） | 合计 |
| --- | ---: | ---: | ---: |
| 分支数（output_*）均值 / 总量 | 5.14 | 5.29 | 187 |
| 有最终轮 rubric 的分支数均值 / 总量 | 4.64 | 4.86 | 170 |
| 精炼 criteria 均值 / 总量 | 37.36 | 38.57 | 1362 |
| 聚合 criteria 均值 / 总量 | 15.86 | 14.21 | 548 |
| family 总数均值 / 总量 | 4.77 | 4.79 | 172 |
| 其中 sum family 均值 / 总量 | 3.41 | 3.79 | 128 |
| 其中 or_group family 均值 / 总量 | 1.36 | 1.00 | 44 |
| 每题目维度分布 | 3 维×10 题、4 维×11 题、5 维×1 题 | 3 维×2 题、4 维×12 题 | — |
| 每题目 family 数分布 | 1 family×3 题、2 family×2 题、3 family×2 题、4 family×3 题、5 family×2 题、6 family×3 题、7 family×5 题、8 family×1 题、9 family×1 题 | 1 family×2 题、3 family×2 题、4 family×1 题、5 family×4 题、6 family×3 题、8 family×1 题、9 family×1 题 | — |

- 共 36 道题、187 个解方向分支；其中 170 个分支生成了最终轮 refined_rubric.json，17 个分支没有（迭代评估未跑或中断）。
- 聚合 rubric 共 548 条 criteria，归并为 172 个 family（sum 128 + or_group 44）。
- 精炼 rubric 平均每题 37.8 条 criteria，经聚合去重后平均每题 15.2 条。

## 国赛（22 题）

| 题目 | 分支数 | 有最终轮 rubric 的分支 | 精炼 criteria 合计 | 聚合 criteria | family 总数 | sum | or_group | 维度 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 高教社杯2014C | 5 | 5/5 | 41 | 12 | 6 | 5 | 1 | 4 |
| 高教社杯2015D | 5 | 5/5 | 37 | 11 | 7 | 6 | 1 | 3 |
| 高教社杯2017B | 5 | 5/5 | 38 | 25 | 1 | 0 | 1 | 3 |
| 高教社杯2017D | 6 | 6/6 | 45 | 9 | 7 | 6 | 1 | 4 |
| 高教社杯2018B | 5 | 5/5 | 38 | 20 | 4 | 3 | 1 | 3 |
| 高教社杯2018D | 5 | 5/5 | 37 | 15 | 7 | 6 | 1 | 3 |
| 高教社杯2019C | 5 | 5/5 | 42 | 10 | 6 | 5 | 1 | 4 |
| 高教社杯2020B | 5 | 5/5 | 38 | 17 | 7 | 5 | 2 | 3 |
| 高教社杯2020C | 6 | 5/6 | 46 | 33 | 1 | 0 | 1 | 3 |
| 高教社杯2020E | 5 | 4/5 | 33 | 19 | 3 | 1 | 2 | 3 |
| 高教社杯2021B | 5 | 2/5 | 18 | 13 | 9 | 8 | 1 | 3 |
| 高教社杯2021C | 5 | 4/5 | 34 | 19 | 3 | 1 | 2 | 4 |
| 高教社杯2021D | 5 | 5/5 | 38 | 13 | 6 | 4 | 2 | 4 |
| 高教社杯2022E | 5 | 5/5 | 40 | 28 | 5 | 4 | 1 | 4 |
| 高教社杯2023C | 5 | 4/5 | 37 | 12 | 8 | 7 | 1 | 4 |
| 高教社杯2023D | 5 | 5/5 | 45 | 7 | 4 | 3 | 1 | 4 |
| 高教社杯2024B | 5 | 5/5 | 37 | 9 | 4 | 3 | 1 | 3 |
| 高教社杯2024C | 5 | 3/5 | 26 | 17 | 1 | 0 | 1 | 3 |
| 高教社杯2025A | 4 | 2/4 | 17 | 12 | 2 | 1 | 1 | 5 |
| 高教社杯2025C | 5 | 5/5 | 36 | 20 | 5 | 0 | 5 | 4 |
| 高教社杯2025D | 6 | 6/6 | 47 | 16 | 2 | 1 | 1 | 4 |
| 高教社杯2026D | 6 | 6/6 | 52 | 12 | 7 | 6 | 1 | 4 |

## 研赛（14 题）

| 题目 | 分支数 | 有最终轮 rubric 的分支 | 精炼 criteria 合计 | 聚合 criteria | family 总数 | sum | or_group | 维度 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| CPMCM2014E | 5 | 5/5 | 39 | 14 | 9 | 8 | 1 | 4 |
| CPMCM2016A | 5 | 5/5 | 40 | 8 | 6 | 5 | 1 | 4 |
| CPMCM2017C | 6 | 5/6 | 39 | 20 | 1 | 0 | 1 | 4 |
| CPMCM2017E | 5 | 3/5 | 23 | 12 | 1 | 0 | 1 | 4 |
| CPMCM2017F | 5 | 5/5 | 42 | 12 | 3 | 2 | 1 | 4 |
| CPMCM2018F | 6 | 5/6 | 38 | 33 | 4 | 3 | 1 | 4 |
| CPMCM2021F | 5 | 4/5 | 28 | 14 | 5 | 4 | 1 | 4 |
| CPMCM2022B | 5 | 5/5 | 39 | 6 | 3 | 2 | 1 | 3 |
| CPMCM2022C | 5 | 5/5 | 38 | 14 | 5 | 4 | 1 | 4 |
| CPMCM2022D | 5 | 5/5 | 44 | 8 | 6 | 5 | 1 | 3 |
| CPMCM2023C | 5 | 5/5 | 40 | 21 | 6 | 5 | 1 | 4 |
| CPMCM2023D | 5 | 5/5 | 40 | 16 | 5 | 4 | 1 | 4 |
| CPMCM2024A | 5 | 5/5 | 37 | 9 | 5 | 4 | 1 | 4 |
| CPMCM2026D | 7 | 6/7 | 53 | 12 | 8 | 7 | 1 | 4 |

## 数据缺口与注意事项

以下题目的部分解方向分支**没有**最终轮 rubric（括号内为 有 rubric 分支数/总分支数）：

- runs-国赛 高教社杯2020C（5/6）：未出 rubric 的分支 output_direction_04_mcdm_entropy_topsis_allocation
- runs-国赛 高教社杯2020E（4/5）：未出 rubric 的分支 output_direction_03_signal_anomaly_leak_detection
- runs-国赛 高教社杯2021B（2/5）：未出 rubric 的分支 output_direction_01_polynomial_rsm、output_direction_03_chemical_kinetics、output_direction_04_mcdm_grey_topsis
- runs-国赛 高教社杯2021C（4/5）：未出 rubric 的分支 output_direction_05_robust_optimization
- runs-国赛 高教社杯2023C（4/5）：未出 rubric 的分支 output_direction_04_hierarchical_bayesian_shrinkage
- runs-国赛 高教社杯2024C（3/5）：未出 rubric 的分支 output_direction_04_simulation_optimization、output_direction_05_decomposition_coordination
- runs-国赛 高教社杯2025A（2/4）：未出 rubric 的分支 output_branch_02_decomposition_optimization、output_branch_03_global_search_heuristic
- runs-研赛 CPMCM2017C（5/6）：未出 rubric 的分支 output_direction_06_network_flow_path_formulation
- runs-研赛 CPMCM2017E（3/5）：未出 rubric 的分支 output_direction_03_simulation_metaheuristic、output_direction_05_cp_bottleneck_scheduling
- runs-研赛 CPMCM2018F（5/6）：未出 rubric 的分支 output_direction_03_column_generation_decomp
- runs-研赛 CPMCM2021F（4/5）：未出 rubric 的分支 output_direction_05_lagrangian_decomposition_crew
- runs-研赛 CPMCM2026D（6/7）：未出 rubric 的分支 output_direction_loo_milp

- 部分题目的聚合结果被压成 **1 个 or_group family**（高教社杯2017B、高教社杯2020C、高教社杯2024C、CPMCM2017C、CPMCM2017E），因此 family 计数为 1，但聚合 criteria 仍有 12–33 条。
- 高教社杯2025A 的聚合映射只纳入 2 个分支（其余分支未产出 refined_rubric.json），且该题方向 rubric 为 5 维骨架，因此维度列显示 5，属于 4 维骨架之外的个例。
- 高教社杯2025A 题根目录另有旧版 `refined_rubric.json` / `refined_rubric_mapping.json`（list 形式），本统计按 `aggregated_*` 文件口径，未使用旧版。
- 维度列是“方向 rubric 维度槽位去重数”，不是语义聚类结果；如需按 4 类语义（建模设定/求解正确性/验证/输出合规）重新归并，需要额外的规则或人工标注。

---

生成脚本：`scripts/stats_rubric_inventory.py`；中间数据：`stats_rubric_inventory.json`。
