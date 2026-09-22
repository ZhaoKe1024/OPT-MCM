# Rubric Workflow

Fresh implementation of a decoupled rubric-side framework for mathematical modeling evaluation.

## Scope

This repository does not solve modeling problems itself.
It consumes external solver submissions and manages:

- structured protocol validation
- rubric-side evaluation flow
- solver-facing feedback artifacts
- counterexample and refinement artifacts
- truthfulness-aware rubric evolution scaffolding

## Current Phase

Phase 4 fusion foundation is implemented:

- core schemas
- protocol definitions
- workflow skeleton
- JSON example assets
- optional OpenAI-compatible LLM scoring
- optional OpenAI-compatible LLM feedback generation
- two-stage LLM scoring path: evidence matching then score assignment
- heuristic counterexample mining over submission plus evaluation artifacts
- optional OpenAI-compatible local refinement proposal generation
- stronger truthfulness guardrail checks
- regression-validation scaffold
- rubric fusion artifact generation
- canonicalization and abstraction-lifting over accepted proposals
- fused rubric output for downstream evaluation experiments
- deterministic fallback when `.env` is not configured

Later phases will add stronger multi-solution counterexample mining, true regression re-scoring, and more advanced fusion logic.

## LLM Configuration

Copy `.env.example` to `.env` and fill:

```text
LLM_BASE_URL=https://api.example.com/v1
LLM_API_KEY=replace-me
LLM_MODEL=replace-me
LLM_TIMEOUT=120
LLM_TEMPERATURE=0.0
LLM_MAX_RETRIES=2
```

If `.env` is missing or incomplete, the workflow still runs with baseline fallback scoring and feedback.

## Quick Start

```bash
pip install -e .
python -m rubric_workflow.workflow.bootstrap
```

This runs over the example assets and writes an iteration bundle to `runs/demo_run`.

## Problem Analysis Prompt Generator

Use this when you want the repository to generate a Claude-Code-ready prompt for upstream task analysis from a raw problem directory.
This workflow is now also the main entry for generating multiple problem-specific solution-direction prompts after analysis is available.

One-line form:

```bash
python -m rubric_workflow.workflow.problem_analysis_prompt --problem-dir "C:\path\to\problem_dir"
```

Git Bash multiline form:

```bash
python -m rubric_workflow.workflow.problem_analysis_prompt \
  --problem-dir "C:\path\to\problem_dir"
```

PowerShell multiline form:

```powershell
python -m rubric_workflow.workflow.problem_analysis_prompt `
  --problem-dir "C:\path\to\problem_dir"
```

By default this writes and then executes a Claude Code input under `runs/problem_analysis_prompts/<problem_dir_name>/`:

- `problem_analysis_claude_input.md`
- `problem_analysis.md`
- `solution_directions/solution_direction_generator_claude_input.md`
- `solution_directions/solution_direction_manifest.json`
- `solution_directions/solution_direction_overview.md`
- `solution_directions/prompts/*.md`

If `problem_analysis.md` does not yet exist, the workflow first runs the analysis stage.
If `problem_analysis.md` already exists, it skips that stage and directly enters the Claude conversation to synthesize multiple solution directions and render one solver prompt per direction.

You can also override the workspace-level prompt and submission schema paths if they are not located next to the problem directory.

```bash
python -m rubric_workflow.workflow.problem_analysis_prompt \
  --problem-dir "C:\path\to\problem_dir" \
  --workspace-root "C:\path\to\workspace" \
  --submission-schema "C:\path\to\submission_schema.json" \
  --base-prompt "C:\path\to\prompt.md"
```

You can stop after analysis only with:

```bash
python -m rubric_workflow.workflow.problem_analysis_prompt \
  --problem-dir "C:\path\to\problem_dir" \
  --analysis-only
```

## Branch Rubric Bootstrap

Use this after solution-direction prompts already exist and you want one initial coarse rubric per branch-like direction.

```powershell
python -m rubric_workflow.workflow.branch_rubric `
  --prompts-dir "runs\problem_analysis_prompts\<problem_name>\solution_directions\prompts" `
  --problem-analysis "runs\problem_analysis_prompts\<problem_name>\problem_analysis.md"
```

By default this writes under the prompt directory's parent run root:

- `rubrics/*.json`
- `rubric_overview/*.md`
- `branch_rubric_manifest.json`
- `branch_rubric_overview.md`

Each rubric is an initial coarse branch-aligned rubric intended for later iterative refinement, not a final fused rubric.

## Iterative Runner

```bash
python -m rubric_workflow.workflow.iterative --max-rounds 3
```

This executes multiple rubric-evolution rounds, carries the fused rubric into the next round, and writes a run-history bundle to `runs/iterative_demo_run`.

The runner supports three handoff modes:

- `load_if_available`: read revised submissions when a next-round file exists, otherwise reuse the current submissions.
- `reuse`: always reuse current submissions.
- `stop`: stop after exporting the revision handoff bundle so an external solver can revise submissions.

To load externally revised submissions, place files under a separate directory and pass `--revision-input-root`.
The expected file name for round 2 is `round_02_submissions.json`, for round 3 `round_03_submissions.json`, and so on.

```bash
python -m rubric_workflow.workflow.iterative \
  --max-rounds 3 \
  --handoff-mode load_if_available \
  --revision-input-root examples/revisions
```
