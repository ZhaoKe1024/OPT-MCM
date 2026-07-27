

<h2 align="center">OPT-MCM: A Near Real-World Benchmark for Operations Research Agents with Rubric Evaluation</h2>
<p align="center">
    <a href="https://github.com/ZhaoKe1024"><strong>Ke Zhao</strong></a><sup>1,*</sup>
    ·
    <a href="#"><strong>Yangde Fu</strong></a><sup>1,3,*</sup>
    ·
    <a href="https://github.com/HQian-AI"><strong>Hong Qian</strong></a><sup>1,2,†</sup>
    ·
    <a href="#"><strong>Xingyu Lu</strong></a><sup>3</sup>
    ·
    <a href="https://github.com/YaolinWen"><strong>Yaolin Wen</strong></a><sup>1,3</sup>
    ·
    <a href="#"><strong>Mengyuan Ma</strong></a><sup>1</sup>
    ·
    <br>
    <a href="#"><strong>Kai Wu</strong></a><sup>1</sup>
    ·
    <a href="https://github.com/Hsiang-1"><strong>Xiang Shu</strong></a><sup>3</sup>
    ·
    <a href="#"><strong>Qitao Shi</strong></a><sup>3</sup>
    ·
    <a href="#"><strong>Ke Tang</strong></a><sup>4</sup>
    ·
    <a href="#"><strong>Aimin Zhou</strong></strong></a><sup>1,2</sup>
    ·
    <a href="#"><strong>Yang Yu</strong></a><sup>5</sup>
    <br>
    <div align='center'>
        <sup>*</sup>Equal Contribution, <sup>†</sup>Corresponding Authors.
    </div>
    <p align="center">
        <b><sup>1</sup>East China Normal University    |   <sup>2</sup>Shanghai Innovation Institute |    <sup>3</sup>AntGroup   |  <sup>4</sup>Southern University of Science and Technology   |   <sup>5</sup>Nanjing University  </b></p> 
    <p align="center">
        <a href="#"><img src='https://img.shields.io/badge/Paper-MiniOpt-red'></a>
        <!-- <a href='https://huggingface.co/ant-opt/LLMOPT-Qwen2.5-14B'><img src='https://img.shields.io/badge/%F0%9F%A4%97%20HuggingFace-Model-yellow'></a>
        <!-- <a href=''><img src='https://img.shields.io/badge/%F0%9F%A4%97%20HuggingFace-Dataset-yellow'></a> -->
        <!-- <a href='https://github.com/antgroup/LLMOPT/tree/main/data/testset'><img src='https://img.shields.io/badge/Dataset-Testset-blue'></a> -->
        <a href='https://github.com/ZhaoKe1024/OPT-MCM'><img src='https://img.shields.io/badge/GitHub-Repo-blue'></a>
  </p>  
</p>
<p align="center">
  <img src="./assets/optmcm-framework.jpg" alt="Framework" width="1000">
</p>

**OPT-MMC**, a benchmark for evaluating end-to-end optimization agents through *near real-world optimization tasks*. Built from mathematical modeling problems spanning diverse real-world decision-making scenarios, **OPT-MMC** characterizes practical optimization projects by incomplete problem specifications, multiple valid solution paradigms, non-verifiable optimal solutions, and deliverable-oriented workflows. Instead of relying on reference solutions, we adopt an rubric evaluation protocol that inherits the assessment philosophy of mathematical modeling experts while refining it into problem-specific, fine-grained, and evidence-grounded criteria suitable for automated evaluation. To construct reliable rubrics, we further propose a collaborative framework that jointly explores diverse solution strategies and iteratively refines evaluation criteria through solution--rubric co-evolution.


# Reliability of OPT-MCM Evaluation Protocol


# Benchmarking the Performance of Agents


# Learning and Evaluation

## Build and Run

```bash
pip install -e .                          # Install in editable mode
python -m rubric_workflow.workflow.iterative --max-rounds 3  # Multi-round evolution
```

## LLM Configuration

Copy `.env.example` to `.env` and set `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`. If `.env` is missing, workflows fall back to deterministic baseline scoring (all items score 0). The `LLM_TEMPERATURE` default is 0.0; `LLM_MAX_RETRIES` defaults to 0. The LLM client (`OpenAICompatibleClient`) is pure stdlib — no external SDK dependencies.




## Architecture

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


## Experiment Scoring Convention

**All cross-agent score comparisons MUST use normalized scores** ("final score" from `scores/baseline_v1_score.md`), NOT raw scores from `baseline_v1_score.json`. The normalized score is computed by `evaluate_aggregated_report.py` via rubric family/route aggregation and is always on a 0-100 scale. Raw `raw_aggregated_score / raw_aggregated_full_score` varies per problem (different rubrics have different total points) and cannot be directly compared across problems.

