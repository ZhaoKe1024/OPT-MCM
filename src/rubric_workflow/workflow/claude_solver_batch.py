from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from rubric_workflow.schemas import Rubric
from rubric_workflow.services.branch_rubric import _extract_branch_context, build_branch_rubric_package
from rubric_workflow.services.io import load_json_with_repairs
from rubric_workflow.workflow.claude_solver_config import (
    DEFAULT_RESULTS_ROOT,
    render_iterative_toml,
    sanitize_filename,
)
from rubric_workflow.workflow.claude_solver_iterative import (
    _resolve_claude_command,
    _resolve_conda_command,
    _run_claude_prompt,
    run_claude_solver_iterations,
)


REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_ANALYSIS_ROOT = REPO_ROOT / "runs" / "problem_analysis_prompts"
DEFAULT_CONFIG_ROOT = REPO_ROOT / "configs" / "workflows"

def _resolve_problem_dirs(analysis_root: Path, requested: list[str]) -> list[Path]:
    if not requested:
        raise ValueError(
            "No problems were specified. Pass one or more problem names under runs/problem_analysis_prompts, "
            "or full problem directory paths."
        )

    candidates = []
    for raw in requested:
        candidate = Path(raw)
        if not candidate.is_absolute():
            candidate = analysis_root / raw
        candidates.append(candidate.resolve())

    resolved: list[Path] = []
    skipped: list[str] = []
    for candidate in candidates:
        prompts_dir = candidate / "solution_directions" / "prompts"
        analysis_path = candidate / "problem_analysis.md"
        if not candidate.is_dir():
            skipped.append(f"{candidate} (directory missing)")
            continue
        if not analysis_path.exists():
            skipped.append(f"{candidate} (missing problem_analysis.md)")
            continue
        if not prompts_dir.is_dir():
            skipped.append(f"{candidate} (missing solution_directions/prompts)")
            continue
        if not any(prompts_dir.glob("*.md")):
            skipped.append(f"{candidate} (no prompt markdown files)")
            continue
        resolved.append(candidate)

    if not resolved:
        details = "; ".join(skipped) if skipped else f"no directories under {analysis_root}"
        raise FileNotFoundError(f"No usable problem-analysis prompt directories found. Details: {details}")
    return resolved


def _load_problem_session_id(problem_dir: Path) -> str:
    session_file = problem_dir / "claude_automation" / "claude_session_id.txt"
    if not session_file.exists():
        raise FileNotFoundError(f"Missing Claude session id file: {session_file}")
    session_id = session_file.read_text(encoding="utf-8").strip()
    if not session_id:
        raise ValueError(f"Empty Claude session id file: {session_file}")
    return session_id


def _build_resume_rubric_prompt(
    *,
    problem_dir: Path,
    prompts_dir: Path,
    rubrics_dir: Path,
    prompt_specs: list[dict[str, str]],
) -> str:
    spec_lines = []
    for item in prompt_specs:
        spec_lines.extend(
            [
                f"- prompt_file: `{item['prompt_path']}`",
                f"  rubric_file: `{item['rubric_path']}`",
            ]
        )
    spec_block = "\n".join(spec_lines)
    return f"""Continue this existing problem-analysis conversation.

Task:
- Read all branch prompts under `{prompts_dir}`.
- For each prompt, write one initial coarse rubric JSON into `{rubrics_dir}`.
- Only create the rubric JSON files listed below.
- Do not create overview, manifest, markdown summary, or any extra file.

Rubric style:
- Keep it intentionally coarse and loose because it will be refined later.
- Prefer 3 to 4 dimensions total.
- Usually 1 criterion per dimension is enough.
- Keep text short.
- Do not use 0/1/2/3 score anchors.
- Every criterion must include:
  - `full_score`
  - `scoring_guidance`
  - `score_anchors: {{}}`
- Keep equivalent valid methods within the same branch family scoreable.
- Focus on broad correctness obligations, feasibility, required outputs, and minimal validation.
- Inside JSON string values, do not use ASCII double quotes `"` for emphasis or scare quotes.
- If you need quotes inside prose, use Chinese quotes `“...”`, single quotes `'...'`, or parentheses instead.

Write these files:
{spec_block}

Each rubric JSON must match this schema:
{{
  "rubric_id": "string",
  "dimensions": [
    {{
      "dimension_id": "string",
      "name": "string",
      "weight": 0.0,
      "criteria": [
        {{
          "criterion_id": "string",
          "name": "string",
          "description": "string",
          "granularity_level": 0,
          "parent_criterion_id": null,
          "full_score": 0.0,
          "required_evidence": ["string"],
          "acceptable_variants": ["string"],
          "failure_modes": ["string"],
          "score_anchors": {{}},
          "scoring_guidance": "string",
          "truthfulness_notes": ["string"]
        }}
      ]
    }}
  ],
  "hard_constraints": ["string"],
  "provenance": {{"source": "branch_prompt_bootstrap_claude_resume", "version": 1}}
}}

After writing all files, reply with one short line only: `rubrics written`.
"""


def _extract_json_payload(text: str) -> dict:
    stripped = text.strip()
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        stripped = "\n".join(lines).strip()
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        start = stripped.find("{")
        end = stripped.rfind("}")
        if start >= 0 and end > start:
            return json.loads(stripped[start : end + 1])
        raise


def _normalize_resume_rubric(payload: dict, branch_id: str) -> Rubric:
    data = dict(payload)
    data["rubric_id"] = data.get("rubric_id") or f"{branch_id}_coarse_rubric_v1"
    data["provenance"] = data.get("provenance") or {
        "source": "branch_prompt_bootstrap_claude_resume",
        "version": 1,
    }
    dimensions = data.get("dimensions", [])
    for d_index, dimension in enumerate(dimensions, start=1):
        dimension.setdefault("dimension_id", f"D{d_index}")
        dimension.setdefault("name", f"Dimension {d_index}")
        criteria = dimension.get("criteria", [])
        for c_index, criterion in enumerate(criteria, start=1):
            criterion.setdefault("criterion_id", f"{dimension['dimension_id']}_C{c_index}")
            criterion.setdefault("name", f"Criterion {c_index}")
            criterion.setdefault("description", "Criterion description is missing.")
            criterion.setdefault("granularity_level", 0)
            criterion.setdefault("parent_criterion_id", None)
            criterion.setdefault("full_score", 10.0)
            criterion.setdefault("required_evidence", [])
            criterion.setdefault("acceptable_variants", [])
            criterion.setdefault("failure_modes", [])
            criterion["score_anchors"] = {}
            criterion.setdefault(
                "scoring_guidance",
                "Award points based on correctness, support, feasibility, and obligation satisfaction. Deduct for unsupported claims or incorrect reasoning.",
            )
            criterion.setdefault("truthfulness_notes", [])

    rubric = Rubric.model_validate(data)
    total = sum(d.weight for d in rubric.dimensions)
    if total > 0:
        for dimension in rubric.dimensions:
            dimension.weight = round(dimension.weight / total, 6)
    else:
        uniform = 1.0 / max(len(rubric.dimensions), 1)
        for dimension in rubric.dimensions:
            dimension.weight = uniform
    for dimension in rubric.dimensions:
        for criterion in dimension.criteria:
            criterion.score_anchors = {}
    return rubric


def _build_claude_resume_branch_rubrics(
    *,
    problem_dir: Path,
    prompts_dir: Path,
    problem_analysis_path: Path,
    output_root: Path,
    startup_cwd: Path,
    conda_env_name: str,
    timeout_seconds: int,
    add_dirs: list[str],
) -> dict:
    prompt_files = sorted(prompts_dir.glob("*.md"))
    if not prompt_files:
        raise FileNotFoundError(f"No prompt files found under {prompts_dir}")

    session_id = _load_problem_session_id(problem_dir)
    conda_cmd = _resolve_conda_command()
    claude_cmd = _resolve_claude_command()
    rubrics_dir = output_root / "rubrics"
    rubrics_dir.mkdir(parents=True, exist_ok=True)

    contexts = []
    prompt_specs = []
    for prompt_path in prompt_files:
        prompt_text = prompt_path.read_text(encoding="utf-8")
        context = _extract_branch_context(prompt_path, prompt_text)
        rubric_path = rubrics_dir / f"{context.branch_id}.json"
        contexts.append((context, prompt_path, rubric_path))
        prompt_specs.append(
            {
                "prompt_path": str(prompt_path.resolve()),
                "rubric_path": str(rubric_path.resolve()),
            }
        )

    add_dirs_resolved = [str(Path(item).resolve()) for item in add_dirs]
    repo_root_str = str(REPO_ROOT.resolve())
    problem_dir_str = str(problem_dir.resolve())
    analysis_parent_str = str(problem_analysis_path.resolve().parent)
    rubrics_dir_str = str(rubrics_dir.resolve())
    prompts_dir_str = str(prompts_dir.resolve())
    for required in [repo_root_str, problem_dir_str, analysis_parent_str, prompts_dir_str, rubrics_dir_str]:
        if required not in add_dirs_resolved:
            add_dirs_resolved.append(required)

    _run_claude_prompt(
        conda_cmd=conda_cmd,
        conda_env_name=conda_env_name,
        claude_cmd=claude_cmd,
        session_id=session_id,
        prompt_text=_build_resume_rubric_prompt(
            problem_dir=problem_dir,
            prompts_dir=prompts_dir,
            rubrics_dir=rubrics_dir,
            prompt_specs=prompt_specs,
        ),
        timeout_seconds=timeout_seconds,
        resume=True,
        cwd=startup_cwd,
        add_dirs=add_dirs_resolved,
        session_name=problem_dir.name,
    )

    generated: list[dict[str, str]] = []
    for context, prompt_path, rubric_path in contexts:
        if not rubric_path.exists():
            raise RuntimeError(f"Claude resume run did not create rubric file: {rubric_path}")
        payload = load_json_with_repairs(rubric_path)
        rubric = _normalize_resume_rubric(payload, context.branch_id)
        rubric_path.write_text(
            json.dumps(rubric.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        generated.append(
            {
                "branch_id": context.branch_id,
                "branch_label": context.branch_label,
                "method_family": context.method_family,
                "prompt_path": str(prompt_path.resolve()),
                "rubric_path": str(rubric_path.resolve()),
                "generation_mode": "claude_resume",
            }
        )

    return {
        "prompts_dir": str(prompts_dir.resolve()),
        "problem_analysis_path": str(problem_analysis_path.resolve()),
        "output_root": str(output_root.resolve()),
        "entries": generated,
        "generation_mode": "claude_resume_batch",
    }


def _build_branch_rubrics(
    *,
    problem_dir: Path,
    prompts_dir: Path,
    problem_analysis_path: Path,
    output_root: Path,
    startup_cwd: str,
    conda_env_name: str,
    dotenv_path: str,
    rubric_mode: str,
    timeout_seconds: int,
    add_dirs: list[str],
) -> dict:
    if rubric_mode == "claude_resume":
        return _build_claude_resume_branch_rubrics(
            problem_dir=problem_dir,
            prompts_dir=prompts_dir,
            problem_analysis_path=problem_analysis_path,
            output_root=output_root,
            startup_cwd=Path(startup_cwd).resolve(),
            conda_env_name=conda_env_name,
            timeout_seconds=timeout_seconds,
            add_dirs=add_dirs,
        )
    return build_branch_rubric_package(
        prompts_dir=prompts_dir,
        problem_analysis_path=problem_analysis_path,
        output_root=output_root,
        dotenv_path=dotenv_path,
        rubric_mode=rubric_mode,
    )

def bootstrap_problem(
    *,
    problem_dir: Path,
    config_root: Path,
    startup_cwd: str,
    conda_env_name: str,
    dotenv_path: str,
    rubric_mode: str,
    max_rounds: int,
    timeout_seconds: int,
    stop_on_unchanged_report: bool,
    write_raw_response: bool,
    add_dirs: list[str],
) -> dict:
    problem_name = problem_dir.name
    analysis_path = (problem_dir / "problem_analysis.md").resolve()
    prompts_dir = (problem_dir / "solution_directions" / "prompts").resolve()
    prompts_parent = prompts_dir.parent.resolve()
    results_root = (DEFAULT_RESULTS_ROOT / problem_name).resolve()
    results_root.mkdir(parents=True, exist_ok=True)

    branch_manifest = _build_branch_rubrics(
        problem_dir=problem_dir,
        prompts_dir=prompts_dir,
        problem_analysis_path=analysis_path,
        output_root=prompts_parent,
        startup_cwd=startup_cwd,
        conda_env_name=conda_env_name,
        dotenv_path=dotenv_path,
        rubric_mode=rubric_mode,
        timeout_seconds=timeout_seconds,
        add_dirs=add_dirs,
    )

    config_root.mkdir(parents=True, exist_ok=True)
    config_name = f"claude_solver_iterative_{sanitize_filename(problem_name)}.toml"
    config_path = (config_root / config_name).resolve()
    config_text = render_iterative_toml(
        problem_name=problem_name,
        branch_manifest=branch_manifest,
        results_root=results_root,
        analysis_path=analysis_path,
        startup_cwd=startup_cwd,
        conda_env_name=conda_env_name,
        dotenv_path=dotenv_path,
        max_rounds=max_rounds,
        timeout_seconds=timeout_seconds,
        stop_on_unchanged_report=stop_on_unchanged_report,
        write_raw_response=write_raw_response,
        add_dirs=add_dirs,
    )
    config_path.write_text(config_text, encoding="utf-8")

    return {
        "problem_name": problem_name,
        "problem_dir": str(problem_dir),
        "prompts_dir": str(prompts_dir),
        "config_path": str(config_path),
        "branch_count": len(branch_manifest["entries"]),
        "generation_mode": str(branch_manifest.get("generation_mode", "mixed")),
        "generation_modes": [str(entry.get("generation_mode", "unknown")) for entry in branch_manifest["entries"]],
    }


async def _run_config(config_path: Path, reset_session: bool, semaphore: asyncio.Semaphore) -> None:
    async with semaphore:
        await run_claude_solver_iterations(config_path, reset_session=reset_session)


async def run_many_configs(config_paths: list[Path], workers: int, reset_session: bool) -> None:
    semaphore = asyncio.Semaphore(max(1, workers))
    await asyncio.gather(*[_run_config(path, reset_session, semaphore) for path in config_paths])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "problems",
        nargs="+",
        help="Problem names under runs/problem_analysis_prompts, or full problem directory paths.",
    )
    parser.add_argument("--analysis-root", default=str(DEFAULT_ANALYSIS_ROOT))
    parser.add_argument("--config-root", default=str(DEFAULT_CONFIG_ROOT))
    parser.add_argument("--startup-cwd", default=".")
    parser.add_argument("--conda-env-name", default="mathmodel")
    parser.add_argument("--dotenv-path", default=".env")
    parser.add_argument("--rubric-mode", choices=["claude_resume", "llm", "auto", "baseline"], default="claude_resume")
    parser.add_argument("--max-rounds", type=int, default=3)
    parser.add_argument("--timeout-seconds", type=int, default=7200)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--reset-session", action="store_true")
    parser.add_argument("--write-raw-response", action="store_true")
    parser.add_argument("--no-stop-on-unchanged-report", action="store_true")
    parser.add_argument("--add-dir", action="append", default=["."])
    args = parser.parse_args()

    analysis_root = Path(args.analysis_root).resolve()
    config_root = Path(args.config_root).resolve()
    problem_dirs = _resolve_problem_dirs(analysis_root, list(args.problems))

    summaries = [
        bootstrap_problem(
            problem_dir=problem_dir,
            config_root=config_root,
            startup_cwd=args.startup_cwd,
            conda_env_name=args.conda_env_name,
            dotenv_path=args.dotenv_path,
            rubric_mode=args.rubric_mode,
            max_rounds=args.max_rounds,
            timeout_seconds=args.timeout_seconds,
            stop_on_unchanged_report=not args.no_stop_on_unchanged_report,
            write_raw_response=args.write_raw_response,
            add_dirs=list(dict.fromkeys(args.add_dir)),
        )
        for problem_dir in problem_dirs
    ]

    for summary in summaries:
        print(
            f"[bootstrapped] {summary['problem_name']} -> {summary['config_path']} "
            f"(branches={summary['branch_count']})"
        )
        if summary.get("generation_mode"):
            print("  generation_mode: " + summary["generation_mode"])

    if args.run:
        asyncio.run(
            run_many_configs(
                [Path(item["config_path"]).resolve() for item in summaries],
                workers=args.workers,
                reset_session=args.reset_session,
            )
        )


if __name__ == "__main__":
    main()
