from __future__ import annotations

import argparse
from pathlib import Path

from rubric_workflow.services.branch_rubric import _extract_branch_context


REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_ANALYSIS_ROOT = REPO_ROOT / "runs" / "problem_analysis_prompts"
DEFAULT_CONFIG_ROOT = REPO_ROOT / "configs" / "workflows"
DEFAULT_RESULTS_ROOT = REPO_ROOT / "runs" / "results"


def sanitize_filename(value: str) -> str:
    invalid = '\\/:*?"<>|'
    result = value
    for char in invalid:
        result = result.replace(char, "_")
    return result.strip(" ._") or "problem"


def to_repo_relative(path: Path) -> str:
    return path.resolve().relative_to(REPO_ROOT).as_posix()


def infer_output_root(results_root: Path, prompt_path: Path, branch_id: str) -> Path:
    stem = prompt_path.stem
    if "_" in stem:
        suffix = stem.split("_", 1)[1]
    else:
        suffix = branch_id
    return results_root / f"output_{suffix}"


def render_iterative_toml(
    *,
    problem_name: str,
    branch_manifest: dict,
    results_root: Path,
    analysis_path: Path,
    startup_cwd: str,
    conda_env_name: str,
    dotenv_path: str,
    max_rounds: int,
    timeout_seconds: int,
    stop_on_unchanged_report: bool,
    write_raw_response: bool,
    add_dirs: list[str],
) -> str:
    lines = [
        f'problem_id = "{problem_name}"',
        "",
        "[defaults]",
        'base_dir = "../.."',
        f'startup_cwd = "{startup_cwd}"',
        f'conda_env_name = "{conda_env_name}"',
        f'dotenv_path = "{dotenv_path}"',
        f"max_rounds = {max_rounds}",
        f"timeout_seconds = {timeout_seconds}",
        f"stop_on_unchanged_report = {str(stop_on_unchanged_report).lower()}",
        f"write_raw_response = {str(write_raw_response).lower()}",
        "add_dirs = [" + ", ".join(f'"{item}"' for item in add_dirs) + "]",
        "",
    ]

    for entry in branch_manifest["entries"]:
        prompt_path = Path(entry["prompt_path"]).resolve()
        branch_id = str(entry["branch_id"])
        branch_family = str(entry["method_family"])
        output_root = infer_output_root(results_root, prompt_path, branch_id)
        lines.extend(
            [
                "[[branches]]",
                f'branch_id = "{branch_id}"',
                f'branch_family = "{branch_family}"',
                f'initial_prompt_path = "{to_repo_relative(prompt_path)}"',
                f'problem_analysis_path = "{to_repo_relative(analysis_path)}"',
                f'initial_rubric_path = "{to_repo_relative(Path(entry["rubric_path"]))}"',
                f'solution_report_path = "{to_repo_relative(output_root / "results" / "solution_report.md")}"',
                f'output_root = "{to_repo_relative(output_root)}"',
                f'workspace_dir = "{to_repo_relative(output_root)}"',
                "",
            ]
        )

    return "\n".join(lines).strip() + "\n"


def build_manifest_from_existing_problem(problem_dir: Path) -> tuple[dict, Path, Path]:
    analysis_path = (problem_dir / "problem_analysis.md").resolve()
    prompts_dir = (problem_dir / "solution_directions" / "prompts").resolve()
    rubrics_dir = (problem_dir / "solution_directions" / "rubrics").resolve()
    prompts_parent = prompts_dir.parent.resolve()

    if not analysis_path.exists():
        raise FileNotFoundError(f"Missing problem analysis: {analysis_path}")
    if not prompts_dir.is_dir():
        raise FileNotFoundError(f"Missing prompts directory: {prompts_dir}")
    if not rubrics_dir.is_dir():
        raise FileNotFoundError(f"Missing rubrics directory: {rubrics_dir}")

    entries: list[dict[str, str]] = []
    for prompt_path in sorted(prompts_dir.glob("*.md")):
        prompt_text = prompt_path.read_text(encoding="utf-8")
        context = _extract_branch_context(prompt_path, prompt_text)
        rubric_path = (rubrics_dir / f"{context.branch_id}.json").resolve()
        if not rubric_path.exists():
            raise FileNotFoundError(f"Missing rubric for {context.branch_id}: {rubric_path}")
        entries.append(
            {
                "branch_id": context.branch_id,
                "branch_label": context.branch_label,
                "method_family": context.method_family,
                "prompt_path": str(prompt_path.resolve()),
                "rubric_path": str(rubric_path),
                "generation_mode": "existing_files",
            }
        )

    if not entries:
        raise FileNotFoundError(f"No prompt files found under {prompts_dir}")

    return (
        {
            "prompts_dir": str(prompts_dir),
            "problem_analysis_path": str(analysis_path),
            "output_root": str(prompts_parent),
            "entries": entries,
            "generation_mode": "existing_files",
        },
        analysis_path,
        prompts_parent,
    )


def write_iterative_config_from_existing_problem(
    *,
    problem_dir: Path,
    config_root: Path,
    results_root: Path | None = None,
    startup_cwd: str = ".",
    conda_env_name: str = "mathmodel",
    dotenv_path: str = ".env",
    max_rounds: int = 3,
    timeout_seconds: int = 7200,
    stop_on_unchanged_report: bool = True,
    write_raw_response: bool = False,
    add_dirs: list[str] | None = None,
) -> Path:
    add_dirs = add_dirs or ["."]
    problem_dir = problem_dir.resolve()
    branch_manifest, analysis_path, _prompts_parent = build_manifest_from_existing_problem(problem_dir)
    effective_results_root = (results_root or DEFAULT_RESULTS_ROOT / problem_dir.name).resolve()
    effective_results_root.mkdir(parents=True, exist_ok=True)
    config_root.mkdir(parents=True, exist_ok=True)
    config_name = f"claude_solver_iterative_{sanitize_filename(problem_dir.name)}.toml"
    config_path = (config_root / config_name).resolve()
    config_text = render_iterative_toml(
        problem_name=problem_dir.name,
        branch_manifest=branch_manifest,
        results_root=effective_results_root,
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
    return config_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("problems", nargs="+", help="Problem names under runs/problem_analysis_prompts, or full paths.")
    parser.add_argument("--analysis-root", default=str(DEFAULT_ANALYSIS_ROOT))
    parser.add_argument("--config-root", default=str(DEFAULT_CONFIG_ROOT))
    parser.add_argument("--results-root", default=str(DEFAULT_RESULTS_ROOT))
    parser.add_argument("--startup-cwd", default=".")
    parser.add_argument("--conda-env-name", default="mathmodel")
    parser.add_argument("--dotenv-path", default=".env")
    parser.add_argument("--max-rounds", type=int, default=3)
    parser.add_argument("--timeout-seconds", type=int, default=7200)
    parser.add_argument("--write-raw-response", action="store_true")
    parser.add_argument("--no-stop-on-unchanged-report", action="store_true")
    parser.add_argument("--add-dir", action="append", default=["."])
    args = parser.parse_args()

    analysis_root = Path(args.analysis_root).resolve()
    config_root = Path(args.config_root).resolve()
    results_root = Path(args.results_root).resolve()
    for raw in args.problems:
        problem_dir = Path(raw)
        if not problem_dir.is_absolute():
            problem_dir = analysis_root / raw
        config_path = write_iterative_config_from_existing_problem(
            problem_dir=problem_dir.resolve(),
            config_root=config_root,
            results_root=results_root / problem_dir.name,
            startup_cwd=args.startup_cwd,
            conda_env_name=args.conda_env_name,
            dotenv_path=args.dotenv_path,
            max_rounds=args.max_rounds,
            timeout_seconds=args.timeout_seconds,
            stop_on_unchanged_report=not args.no_stop_on_unchanged_report,
            write_raw_response=args.write_raw_response,
            add_dirs=list(dict.fromkeys(args.add_dir)),
        )
        print(f"[regenerated] {problem_dir.name} -> {config_path}")


if __name__ == "__main__":
    main()
