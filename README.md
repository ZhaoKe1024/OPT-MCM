

<h2 align="center">OPT-MCM: A Near Real-World Benchmark for Operations Research Agents with Rubric Evaluation</h2>
<p align="center">
    <a href="https://github.com/ZhaoKe1024"><strong>Ke Zhao</strong></a><sup>1,*</sup>
    ·
    <a href="#"><strong>Yangde Fu</strong></a><sup>1,*</sup>
    ·
    <a href="https://github.com/HQian-AI"><strong>Hong Qian</strong></a><sup>1,5,†</sup>
    ·
    <a href="#"><strong>Xingyu Lu</strong></a><sup>2,†</sup>
    ·
    <a href="https://github.com/YaolinWen"><strong>Yaolin Wen</strong></a><sup>1</sup>
    ·
    <a href="#"><strong>Mengyuan Ma</strong></a><sup>1</sup>
    ·
    <br>
    <a href="#"><strong>Kai Wu</strong></a><sup>1</sup>
    ·
    <a href="https://github.com/Hsiang-1"><strong>Xiang Shu</strong></a><sup>2</sup>
    ·
    <a href="#"><strong>Qitao Shi</strong></a><sup>2</sup>
    ·
    <a href="#"><strong>Ke Tang</strong></a><sup>4</sup>
    ·
    <a href="#"><strong>Aimin Zhou</strong></strong></a><sup>1,5</sup>
    ·
    <a href="#"><strong>Yang Yu</strong></a><sup>3</sup>
    <br>
    <div align='center'>
        <sup>*</sup>Equal Contribution, <sup>†</sup>Corresponding Authors.
    </div>
    <p align="center">
        <b><sup>1</sup>East China Normal University |    <sup>2</sup>AntGroup   |   <sup>3</sup>Nanjing University   |  <sup>4</sup>Southern University of Science and Technology      |   <sup>5</sup>Shanghai Innovation Institute
        </b></p> 
    <p align="center">
        <a href="#"><img src='https://img.shields.io/badge/Paper-OPTMCM-red'></a>
        <!-- <a href='https://huggingface.co/ant-opt/LLMOPT-Qwen2.5-14B'><img src='https://img.shields.io/badge/%F0%9F%A4%97%20HuggingFace-Model-yellow'></a>
        <!-- <a href=''><img src='https://img.shields.io/badge/%F0%9F%A4%97%20HuggingFace-Dataset-yellow'></a> -->
        <!-- <a href='https://github.com/antgroup/LLMOPT/tree/main/data/testset'><img src='https://img.shields.io/badge/Dataset-Testset-blue'></a> -->
        <a href='https://github.com/ZhaoKe1024/OPT-MCM'><img src='https://img.shields.io/badge/GitHub-Repo-blue'></a>
        <!-- <a href='https://huggingface.co/spaces/CullenZhao/OPT-MCM-leaderboard'><img src='https://img.shields.io/badge/Huggingface-Leaderboard-yellow'></a> -->
  </p>  
</p>

**OPT-MCM**, a benchmark for evaluating end-to-end optimization agents through *near real-world optimization tasks*. Built from mathematical modeling problems spanning diverse real-world decision-making scenarios, **OPT-MCM** characterizes practical optimization projects by incomplete problem specifications, multiple valid solution paradigms, non-verifiable optimal solutions, and deliverable-oriented workflows. Instead of relying on reference solutions, we adopt an rubric evaluation protocol that inherits the assessment philosophy of mathematical modeling experts while refining it into problem-specific, fine-grained, and evidence-grounded criteria suitable for automated evaluation. To construct reliable rubrics, we further propose a collaborative framework that jointly explores diverse solution strategies and iteratively refines evaluation criteria through **solution-rubric co-evolution (SRCE)**.


# 🚀 Benchmark Overview

| Component | Description |
|-----------|-------------|
| Benchmark Name | **OPT-MCM** |
| Task Source | [China Undergraduate Mathematical Contest in Modeling (CUMCM)](https://dxs.moe.gov.cn/zx/hd/sxjm/sxjmlw/) and China Postgraduate Mathematical Contest in Modeling (CPMCM) (https://cpipc.acge.org.cn/cw/hp/4) |
| Number of Tasks | 34 optimization tasks |
| Evaluation Target | End-to-end optimization agents |
| Output Format | Structured textual solution reports |
| Evaluation Method | Task-specific Rubric-based evaluation |
| Rubric Construction | Solution-Rubric Co-Evolution (SRCE) |
| Validation | Expert alignment + reliability analysis |


## OPT-MCM Dataset:
A comprehensive dataset of OPT-MCM that includes problem dataset, Rubrics dataset, and Rubrics validation dataset. [https://huggingface.co/datasets/CullenZhao/OPT-MCM-Datasets](https://huggingface.co/datasets/CullenZhao/OPT-MCM-Datasets)
1. dataset_zh/dataset_en: Problem Dataset. A collection of 34 problems from CUMCM and CPMCM, accompanied by corresponding problem_analysis files (in Markdown format). The dataset is provided in both English (dataset_en) and Chinese (dataset_cn) versions; note that the experiments in the paper were conducted using dataset_cn.
2. rubrics: Rubric Dataset. Rubrics generated for each problem via the Solution-Rubric Co-Evolution framework proposed in "OPT-MCM." These rubrics are designed to evaluate solution reports produced by agent systems.
3. controlled-quality_validation_set: Validation Dataset. The "controlled-quality validation set" used in Experiment "5.1 Benchmark Reliability" of "OPT-MCM." This dataset is employed to assess rubrics based on three criteria: (1) quality discrimination, (2) evaluation stability, and (3) cross-sample consistency.


## Update Log
- 2026.11: We have release the full dataset of OPT-MCM at [Zenodo](https://zenodo.org/records/25458587) and 😊[Huggingface](https://huggingface.co/datasets/CullenZhao/OPT-MCM-Datasets).
- 2026.11.10 [Our paper](./paper/KDD2027_OPT-MCM_full.pdf) "OPT-MCM: A Near Real-World Benchmark for End-to-End Optimization Agents with Co-Evolving Rubrics" accepted by KDD2027! 🔥
- 2026.10.07 `./experiments/summary_update1.md`: Added the supplementary experiment summary — records **the new experimental results added during the rebuttal phase**.
- 2026.10.07 `./evaluation/official_rubrics/`: Added the official grading rubrics — Markdown files containing the official evaluation rubrics for the CUMCM tasks in the Dataset.
- 2026.10.07 `./quality_controlled_generation/degraded_samples/`: Added the controlled-quality validation set — files used for the controlled-quality validation set in Experiment 5.1 of the paper.

# Overview
<p align="center">
  <img src="./assets/optmcm-framework.jpg" alt="Framework" width="1000">
</p>

# Benchmarking the Performance of Agents

We evaluated the following baselines:

**Autonomous Agent System**
- OpenClaw
- Hermes

**Coding Agent**
- Codex
- ClaudeCode
- OpenCode

**Agent with Designed Workflow**
- [MM-Agent](https://github.com/usail-hkust/LLM-MM-Agent)
- [MathModelAgent](https://github.com/jihe520/MathModelAgent)

## Evaluation the Rubrics of OPT-MCM

For the results generated by these agents on the CUMCM2025 Task-D, the correlation coefficient statistics among OPTMCM, MMBench, and expert scores are summarized as follows. Here, we also shared the official evaluation rubrics of CUMCM we found and used for evaluating rubrics of OPT-MCM, which can be found in [./evaluation/official_rubrics/](./evaluation/official_rubrics/).

<table>
  <caption>
    Agreement between automatic evaluation and expert assessment. OPT-MCM achieves substantially higher ranking consistency with expert judgments.
  </caption>

  <thead>
    <tr>
      <th>Evaluation Pipeline</th>
      <th>Pearson r</th>
      <th>Spearman ρ</th>
    </tr>
  </thead>

  <tbody>
    <tr>
      <td><b>OPT-MCM Rubric</b></td>
      <td><b>0.9249</b></td>
      <td><b>0.9196</b></td>
    </tr>
    <tr>
      <td>MM-Bench Rubric</td>
      <td>0.7415</td>
      <td>0.7099</td>
    </tr>
  </tbody>
</table>



The data source used to construct the quality-controlled validation set is [https://dxs.moe.gov.cn/zx/hd/sxjm/sxjmlw/](https://dxs.moe.gov.cn/zx/hd/sxjm/sxjmlw/), 

with the synthesis code provided in ./quality_controlled_generation/generate_paper_samples.py, 

resulting in a total of 52(number of samples) × 5(the number of quality levels) samples. The evaluation results obtained using this validation set are summarized in the table below:

<table>
  <caption>
    The mean scores and average standard deviations obtained from five independent repeated evaluations on controlled-quality validation set using MM-Bench rubric and OPT-MCM rubrics.
  </caption>
  <thead>
    <tr>
      <th rowspan="2">Rubrics Engine</th>
      <th colspan="5">Solution Quality Level</th>
    </tr>
    <tr>
      <th>Unsuccessful</th>
      <th>Poor</th>
      <th>Average</th>
      <th>Good</th>
      <th>Outstanding</th>
    </tr>
  </thead>

  <tbody>
    <tr>
      <td><b>MM-Bench ($\mu_{\ell}$)</b></td>
      <td>41.84</td>
      <td>39.18</td>
      <td>42.49</td>
      <td>48.37</td>
      <td>53.03</td>
    </tr>
    <tr>
      <td><b>MM-Bench ($\bar{\sigma}_{\ell}$)</b></td>
      <td>6.06</td>
      <td>6.28</td>
      <td>5.12</td>
      <td>5.77</td>
      <td>7.43</td>
    </tr>
    <tr>
      <td colspan="6"></td>
    </tr>
    <tr>
      <td><b>OPT-MCM ($\mu_{\ell}$)</b></td>
      <td>14.69</td>
      <td>17.81</td>
      <td>25.87</td>
      <td>27.05</td>
      <td>28.68</td>
    </tr>
    <tr>
      <td><b>OPT-MCM ($\bar{\sigma}_{\ell}$)</b></td>
      <td>6.25</td>
      <td>6.54</td>
      <td>7.10</td>
      <td>6.45</td>
      <td>7.74</td>
    </tr>
  </tbody>
</table>

Reference: [MM-Bench / MM-Agent](https://github.com/usail-hkust/LLM-MM-Agent)



## Benchmarking Agents (fixed base model API is Deepseek-V4-Pro (thinking))
The scoring results assigned by OPTMCM to each group of baselines are presented in the table below (These evaluatiion experiment are completed before 2026.06.01, reproducibility is guaranteed only when utilizing the identical versions specified in this study):

<table>
  <caption>
    Comparison of representative optimization agent frameworks under the same backbone model DeepSeek-V4-Pro (DSv4Pro).
    Combining autonomous execution with domain-specific optimization methodologies yields the strongest performance.
  </caption>

  <thead>
    <tr>
      <th>Agent Category</th>
      <th>Agent</th>
      <th>Average Score</th>
    </tr>
  </thead>

  <tbody>
    <tr>
      <td rowspan="2"><b>Manually Designed Workflow</b></td>
      <td>MathModelAgent</td>
      <td>44.3</td>
    </tr>
    <tr>
      <td>MM-Agent</td>
      <td>31.4</td>
    </tr>
    <tr>
      <td rowspan="2"><b>Autonomous</b></td>
      <td>OCL + DSv4Pro (base)</td>
      <td>51.7</td>
    </tr>
    <tr>
      <td>Hermes + DSv4Pro</td>
      <td>47.8</td>
    </tr>
    <tr>
      <td rowspan="3"><b>Coding Agent</b></td>
      <td>Codex + DSv4Pro</td>
      <td>55.8</td>
    </tr>
    <tr>
      <td>Claude Code + DSv4Pro</td>
      <td>51.0</td>
    </tr>
    <tr>
      <td>OpenCode + DSv4Pro</td>
      <td>43.4</td>
    </tr>
    <tr>
      <td rowspan="2"><b>Autonomous + Method</b></td>
      <td>OCL + DSv4Pro + MM-Agent</td>
      <td><b>56.0</b></td>
    </tr>
    <tr>
      <td>OCL + DSv4Pro + MMA</td>
      <td>55.7</td>
    </tr>
  </tbody>
</table>

## Benchmarking LLMs API (fixed Agent System API is Openclaw)
Comparison of backbone language models using the same autonomous agent framework (OpenClaw). Stronger foundation models generally achieve higher benchmark performance (These evaluatiion experiment are completed before 2026.06.20, reproducibility is guaranteed only when utilizing the identical versions specified in this study):

<table><thead>
    <tr>
      <th>Metric</th>
      <th>GPT-5.5</th>
      <th>DeepSeek-V4-Pro</th>
      <th>GLM-5.2</th>
      <th>Kimi-2.7</th>
      <th>Qwen3.7-Max</th>
      <th>GPT-5.4</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><b>Avg.</b></td>
      <td><b>59.0</b></td>
      <td>51.7</td>
      <td>49.8</td>
      <td>45.9</td>
      <td>44.6</td>
      <td>43.3</td>
    </tr>
  </tbody>
</table>


# Build and Run

```bash
pip install -e .                          # Install in editable mode
python -m rubric_workflow.workflow.iterative --max-rounds 3  # Multi-round evolution
```


## LLM Configuration

Copy `.env.example` to `.env` and set `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`. If `.env` is missing, workflows fall back to deterministic baseline scoring (all items score 0). The `LLM_TEMPERATURE` default is 0.0; `LLM_MAX_RETRIES` defaults to 0. The LLM client (`OpenAICompatibleClient`) is pure stdlib — no external SDK dependencies.



## Problem Analysis + Rubric Pipeline (pure-Python API)

Four-stage pipeline for generating `problem_analysis.md`, initial branch rubrics, the final
iterative-refined rubric, and the aggregated refined rubric mapping. All stages are pure Python
(stdlib `urllib`) and do **not** require Claude Code, Codex, Hermes, or any other external product.
API credentials are loaded anonymously from `./private/llm_config.json` (profile
`deepseek_reasoner`, file is git-ignored) and can be overridden with `--api-key`, `--base-url`,
and `--model`.

### 1) Problem Analysis

```bash
python scripts/run_problem_analysis_prompt_api.py --problem-dir ./dataset/CUMCM2026D
```

Writes under `runs/problem_analysis_prompts/CUMCM2026D/`:

- `problem_analysis.md`
- `solution_directions/solution_direction_generator_claude_input.md`
- `solution_directions/solution_direction_manifest.json` / `solution_direction_overview.md`
- `solution_directions/prompts/*.md` (one solver prompt per direction)

### 2) Init Rubric (Branch Rubric Bootstrap)

```bash
python scripts/run_branch_rubric_api.py \
  --prompts-dir runs/problem_analysis_prompts/CUMCM2026D/solution_directions/prompts \
  --problem-analysis runs/problem_analysis_prompts/CUMCM2026D/problem_analysis.md
```

Writes one initial coarse rubric per solver direction:

- `solution_directions/rubrics/*.json`
- `solution_directions/rubric_overview/*.md`
- `solution_directions/branch_rubric_manifest.json` / `branch_rubric_overview.md`

Use `--skip-existing` for idempotent reruns; failed branches are skipped after `--max-retry` retries.

### 3) Iterative-refined Rubric (Solution-Rubric Co-Evolve)

```bash
python scripts/run_rubric_coevolve_api.py \
  --problem-analysis runs/problem_analysis_prompts/CUMCM2026D/problem_analysis.md \
  --prompts-dir runs/problem_analysis_prompts/CUMCM2026D/solution_directions/prompts \
  --rubrics-dir runs/problem_analysis_prompts/CUMCM2026D/solution_directions/rubrics \
  --output-root runs/rubric_coevolve/CUMCM2026D \
  --max-rounds 3
```

Rounds run sequentially; inside each round all active solver branches are explored in parallel
using `ProcessingThread(threading.Thread)` (see `src/common_codes/multithreading.py`). Use
`--threads N` to control the per-round worker count (default: auto = `min(6, active_branches)`).

For each solver branch this co-evolves the solution report and the rubric:

1. solver API writes/revises `solution_report.md` from the current solver prompt
2. single-pass API evaluates the report and refines the rubric
3. the refined rubric and feedback become the next round's inputs

Outputs under `runs/rubric_coevolve/CUMCM2026D/`:

- `branches/<branch_id>/round_*/artifacts/{evaluation.md,feedback.md,refined_rubric.json}`
- `branches/<branch_id>/final/refined_rubric.json`
- `final/final_rubric.json` (fused final rubric)

Use `--resume` to skip branches that already have a `final/refined_rubric.json` and run only the
remaining ones.

### 4) Aggregated Refined Rubric (mapping form)

```bash
python scripts/run_aggregated_refined_rubric_api.py \
  --rubric D01=runs/rubric_coevolve/CUMCM2026D/branches/direction_01_milp_conflict_graph/final/refined_rubric.json \
  --rubric D02=runs/rubric_coevolve/CUMCM2026D/branches/direction_02_grid_resource_packing/final/refined_rubric.json \
  --rubric D03=runs/rubric_coevolve/CUMCM2026D/branches/direction_03_cp_sat_scheduling/final/refined_rubric.json \
  --rubric D04=runs/rubric_coevolve/CUMCM2026D/branches/direction_04_priority_layered_heuristic/final/refined_rubric.json \
  --rubric D05=runs/rubric_coevolve/CUMCM2026D/branches/direction_05_metaheuristic_multiobjective/final/refined_rubric.json \
  --rubric D06=runs/rubric_coevolve/CUMCM2026D/branches/direction_06_scenario_robustness_analysis/final/refined_rubric.json \
  --output-dir runs/rubric_coevolve/CUMCM2026D/aggregated \
  --output-prefix aggregated_refined_rubric
```

An LLM planner selects and organizes existing criteria from the six branch refined rubrics
(no wording is rewritten); downstream code clones the original criteria and writes:

- `aggregated_refined_rubric.json` — aggregated criteria list
- `aggregated_refined_rubric_mapping.json` — mapping with `source_rubrics`, `selected_criteria_order`, `source_coverage`, `families`, and `final_formula`
- `aggregated_refined_rubric_plan.json` — the LLM aggregation plan

Use `--enable-audit` for an extra LLM audit pass, or `--results-dir` for auto-discovery.

## Experiment Scoring Convention

**All cross-agent score comparisons MUST use normalized scores** ("final score" from `scores/baseline_v1_score.md`), NOT raw scores from `baseline_v1_score.json`. The normalized score is computed by `evaluate_aggregated_report.py` via rubric family/route aggregation and is always on a 0-100 scale. Raw `raw_aggregated_score / raw_aggregated_full_score` varies per problem (different rubrics have different total points) and cannot be directly compared across problems.




# Project Architecture of OPT-MCM

Three layers under `src/rubric_workflow/`:

### `schemas/` — Pydantic data models (no logic)
Core types: `ProblemSpec`, `SolutionSubmission`, `SolutionPackage` (8 sub-components), `Rubric` (`Dimension` → `Criterion`), `EvaluationRecord` (`CriterionResult`), `CounterexampleCase`, `RefinementProposal`, `FusionArtifact`, `IterationArtifact`, `RevisionHandoffBundle`.

### `services/` — Business logic (strategy pattern)
Nearly every service has three variants + an auto-selector:
- `Baseline*` — deterministic, no LLM needed
- `Heuristic*` — rule-based local scoring (file patterns, keyword matching)
- `LLMBased*` — sends context to OpenAI-compatible API for judgment
- `Auto*` — tries LLM if `RUBRIC_USE_LLM_SCORER=1` is set, otherwise falls back

Key services in pipeline order: `SubmissionNormalizer` → `AutoRubricScorer` → `AutoFeedbackGenerator` → `CounterexampleMiner` → `AutoRubricRefiner` → `TruthfulnessGuardrail` → `RefinementRegressionValidator` → `RubricFusionService` → `RevisionHandoffService`.

`AutoRubricRefiner` uses round-dependent granularity: round 1 = coarse→structured, round 2 = separation of obligations, round 3 = atomic auditability, round 4+ = precision tightening.

### `workflow/` — Orchestration (runnable entry points)
- `round.py` — the core pipeline: normalize → score → feedback → mine → propose → guardrail → regress → fuse → handoff → store
- `iterative.py` — wraps `round.py` across multiple rounds with three handoff modes (`reuse`, `load_if_available`, `stop`)
- `bootstrap.py` — single-round demo wrapper
- `claude_solver_iterative.py` — TOML-config-driven solver orchestration using Claude Code as the external solver
- `single_pass_core.py` — alternative pipeline that combines evaluation + refinement + feedback in a single LLM call (two-phase: first eval+feedback, then refined rubric)
- `problem_analysis_prompt.py` — generates Claude Code prompts for upstream problem analysis and solution-direction synthesis
- `branch_rubric.py` — bootstraps initial coarse rubrics from solution-direction prompts


## Workflow Entry Points

| Module | Purpose |
|--------|---------|
| `problem_analysis_prompt` | Analyze problem → synthesize solution directions → render solver prompts |
| `branch_rubric` | Bootstrap initial coarse rubric per solution direction |
| `claude_solver_iterative` | Run solver (Claude Code) with TOML config, iteratively revise |
| `iterative` | Multi-round rubric evolution with handoff to external solver |
| `single_pass_iterative` | Multi-round single-pass (eval+refine+feedback in one call) |
| `evaluate_aggregated_report` | Evaluate against a pre-merged rubric |
| `evaluate_branch_reports` | Evaluate against branch-specific rubrics |


# Reference

If you find this repository useful, please consider citing:

```bibtex
@inproceedings{optmcm2027kdd,
  title     = {OPT-MCM: A Near Real-World Benchmark for End-to-End Optimization Agents with Co-Evolving Rubrics},
  author    = {Ke Zhao, Yangde Fu, Hong Qian, Xingyu Lu, Yaolin Wen, Mengyuan Ma, Kai Wu, Xiang Shu, Qitao Shi, Ke Tang, Aimin Zhou, Yang Yu},
  booktitle = {Proceedings of the 33rd ACM SIGKDD Conference on Knowledge Discovery and Data Mining (KDD)},
  year      = {2027},
  address   = {San Jose, CA}
}
```
