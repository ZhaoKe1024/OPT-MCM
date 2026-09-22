# 解法方向 Prompt 总览

- problem_dir: `C:\Users\culle\Documents\PythonProjects\OPT-MCM\dataset\CUMCM2026D`
- problem_analysis: `C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\problem_analysis_prompts\CUMCM2026D\problem_analysis.md`
- manifest: `C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\problem_analysis_prompts\CUMCM2026D\solution_directions\solution_direction_manifest.json`

## 01. 冲突图与混合整数规划集中消解

- direction_id: `direction_01_milp_conflict_graph`
- method_family: `MILP/冲突图精确优化`
- prompt_path: `C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\problem_analysis_prompts\CUMCM2026D\solution_directions\prompts\01_direction_01_milp_conflict_graph.md`
- output_dir: `C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\results\CUMCM2026D\output_direction_01_milp_conflict_graph`

## 02. 时频栅格占用与最大可放置块模型

- direction_id: `direction_02_grid_resource_packing`
- method_family: `离散资源网格/二维矩形打包`
- prompt_path: `C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\problem_analysis_prompts\CUMCM2026D\solution_directions\prompts\02_direction_02_grid_resource_packing.md`
- output_dir: `C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\results\CUMCM2026D\output_direction_02_grid_resource_packing`

## 03. 约束规划与离散时间调度模型

- direction_id: `direction_03_cp_sat_scheduling`
- method_family: `CP-SAT/约束满足`
- prompt_path: `C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\problem_analysis_prompts\CUMCM2026D\solution_directions\prompts\03_direction_03_cp_sat_scheduling.md`
- output_dir: `C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\results\CUMCM2026D\output_direction_03_cp_sat_scheduling`

## 04. 优先级硬分层与两阶段消解

- direction_id: `direction_04_priority_layered_heuristic`
- method_family: `分层优先级/阶段式启发式`
- prompt_path: `C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\problem_analysis_prompts\CUMCM2026D\solution_directions\prompts\04_direction_04_priority_layered_heuristic.md`
- output_dir: `C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\results\CUMCM2026D\output_direction_04_priority_layered_heuristic`

## 05. 多目标元启发式搜索与Pareto方案生成

- direction_id: `direction_05_metaheuristic_multiobjective`
- method_family: `遗传/模拟退火/禁忌搜索`
- prompt_path: `C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\problem_analysis_prompts\CUMCM2026D\solution_directions\prompts\05_direction_05_metaheuristic_multiobjective.md`
- output_dir: `C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\results\CUMCM2026D\output_direction_05_metaheuristic_multiobjective`

## 06. 多场景消歧与鲁棒边界分析

- direction_id: `direction_06_scenario_robustness_analysis`
- method_family: `场景分析/敏感性分析`
- prompt_path: `C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\problem_analysis_prompts\CUMCM2026D\solution_directions\prompts\06_direction_06_scenario_robustness_analysis.md`
- output_dir: `C:\Users\culle\Documents\PythonProjects\OPT-MCM\runs\results\CUMCM2026D\output_direction_06_scenario_robustness_analysis`
