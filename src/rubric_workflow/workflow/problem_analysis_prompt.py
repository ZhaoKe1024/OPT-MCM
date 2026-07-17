from __future__ import annotations

import argparse
from pathlib import Path

from rubric_workflow.services.problem_analysis import (
    DEFAULT_RESULTS_ROOT,
    build_problem_analysis_prompt_package,
    build_solution_direction_prompt_package,
    render_solution_direction_prompts,
    resolve_problem_dir,
)
from rubric_workflow.workflow.claude_solver_iterative import (
    _append_text,
    _prepare_session_id,
    _read_text,
    _resolve_claude_command,
    _resolve_conda_command,
    _run_claude_prompt,
    _write_text,
)


def default_output_root(problem_dir: str | Path) -> Path:
    return Path("runs") / "problem_analysis_prompts" / Path(problem_dir).name


def default_results_root(problem_dir: str | Path) -> Path:
    return DEFAULT_RESULTS_ROOT / Path(problem_dir).name


def _run_stage(
    *,
    session_id: str,
    resume: bool,
    prompt_path: Path,
    startup_cwd: Path,
    add_dirs: list[str],
    conda_env_name: str,
    timeout_seconds: int,
    session_name: str,
) -> str:
    conda_cmd = _resolve_conda_command()
    claude_cmd = _resolve_claude_command()
    stdout, _completed_process, _command = _run_claude_prompt(
        conda_cmd=conda_cmd,
        conda_env_name=conda_env_name,
        claude_cmd=claude_cmd,
        session_id=session_id,
        prompt_text=_read_text(prompt_path),
        timeout_seconds=timeout_seconds,
        resume=resume,
        cwd=startup_cwd,
        add_dirs=add_dirs,
        session_name=session_name,
    )
    return stdout


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--problem-dir", required=True)
    parser.add_argument("--workspace-root", default=None)
    parser.add_argument("--submission-schema", default=None)
    parser.add_argument("--base-prompt", default=None)
    parser.add_argument("--output-root", default=None)
    parser.add_argument("--results-root", default=None)
    parser.add_argument("--prompt-template", default="configs/prompts/problem_analysis_claude.txt")
    parser.add_argument(
        "--direction-prompt-template",
        default="configs/prompts/solution_direction_generator_claude.txt",
    )
    parser.add_argument(
        "--solver-direction-template",
        default="configs/prompts/solver_direction_prompt.txt",
    )
    parser.add_argument("--startup-cwd", default=".")
    parser.add_argument("--conda-env-name", default="mathmodel")
    parser.add_argument("--timeout-seconds", type=int, default=7200)
    parser.add_argument("--session-name", default=None)
    parser.add_argument("--reset-session", action="store_true")
    parser.add_argument("--prompt-only", action="store_true")
    parser.add_argument("--render-directions-only", action="store_true")
    parser.add_argument("--analysis-only", action="store_true")
    parser.add_argument("--force-analysis", action="store_true")
    parser.add_argument("--add-dir", action="append", default=[])
    args = parser.parse_args()

    output_root = args.output_root or str(default_output_root(args.problem_dir))
    results_root = args.results_root or str(default_results_root(args.problem_dir))
    resolved_problem_dir = resolve_problem_dir(args.problem_dir, workspace_root=args.workspace_root)
    summary = build_problem_analysis_prompt_package(
        problem_dir=args.problem_dir,
        output_root=output_root,
        workspace_root=args.workspace_root,
        submission_schema_path=args.submission_schema,
        base_prompt_path=args.base_prompt,
        prompt_template_path=args.prompt_template,
    )
    output_root_path = Path(summary["output_root"]).resolve()
    results_root_path = Path(results_root).resolve()
    prompt_path = Path(summary["prompt_path"]).resolve()
    analysis_output_path = Path(summary["analysis_output_path"]).resolve()

    direction_summary = build_solution_direction_prompt_package(
        problem_dir=args.problem_dir,
        output_root=output_root,
        prompt_template_path=args.direction_prompt_template,
    )
    direction_prompt_path = Path(direction_summary["direction_prompt_path"]).resolve()
    direction_manifest_path = Path(direction_summary["direction_manifest_path"]).resolve()
    direction_overview_path = Path(direction_summary["direction_overview_path"]).resolve()

    if args.render_directions_only:
        if not analysis_output_path.exists():
            raise RuntimeError(f"Cannot render direction prompts without analysis file: {analysis_output_path}")
        if not direction_manifest_path.exists():
            raise RuntimeError(f"Cannot render direction prompts without manifest file: {direction_manifest_path}")
        rendered_summary = render_solution_direction_prompts(
            problem_dir=args.problem_dir,
            output_root=output_root,
            manifest_path=direction_manifest_path,
            results_root=results_root,
            prompt_template_path=args.solver_direction_template,
        )
        print({**summary, **direction_summary, **rendered_summary, "render_directions_only": True})
        return

    if args.prompt_only:
        print({**summary, **direction_summary})
        return

    automation_root = output_root_path / "claude_automation"
    session_id_file = automation_root / "claude_session_id.txt"
    transcript_path = automation_root / "claude_transcript.md"
    claude_output_path = automation_root / "claude_last_output.md"
    startup_cwd = Path(args.startup_cwd).resolve()
    session_name = args.session_name or Path(args.problem_dir).name
    add_dirs = [str(Path(item).resolve()) for item in args.add_dir] + [
        str(resolved_problem_dir),
        str(output_root_path),
    ]

    analysis_exists = analysis_output_path.exists() and not args.force_analysis
    session_id = _prepare_session_id(session_id_file, reset=args.reset_session or not analysis_exists)

    transcript_header = "\n".join(
        [
            f"# {session_name}",
            "",
            f"- session_id: `{session_id}`",
            f"- problem_dir: `{resolved_problem_dir}`",
            f"- problem_analysis_prompt_path: `{prompt_path}`",
            f"- analysis_output_path: `{analysis_output_path}`",
            f"- direction_prompt_path: `{direction_prompt_path}`",
            f"- direction_manifest_path: `{direction_manifest_path}`",
            f"- direction_overview_path: `{direction_overview_path}`",
            f"- output_root: `{output_root_path}`",
            f"- results_root: `{results_root_path}`",
            f"- startup_cwd: `{startup_cwd}`",
            f"- conda_env_name: `{args.conda_env_name}`",
            "",
        ]
    )
    _write_text(transcript_path, transcript_header)

    stage_outputs: list[str] = []

    if analysis_exists:
        _append_text(
            transcript_path,
            "\n".join(
                [
                    "## analysis_stage",
                    "",
                    "- skipped: existing `problem_analysis.md` detected",
                    f"- analysis_output_path: `{analysis_output_path}`",
                    "",
                ]
            ),
        )
    else:
        claude_output = _run_stage(
            session_id=session_id,
            resume=False,
            prompt_path=prompt_path,
            startup_cwd=startup_cwd,
            add_dirs=add_dirs,
            conda_env_name=args.conda_env_name,
            timeout_seconds=args.timeout_seconds,
            session_name=session_name,
        )
        stage_outputs.append(claude_output)
        if not analysis_output_path.exists():
            raise RuntimeError(f"Claude Code finished, but analysis file was not created: {analysis_output_path}")
        _append_text(
            transcript_path,
            "\n".join(
                [
                    "## analysis_stage",
                    "",
                    f"- prompt_path: `{prompt_path}`",
                    f"- analysis_output_path: `{analysis_output_path}`",
                    "",
                    "Claude output:",
                    "```text",
                    claude_output.rstrip(),
                    "```",
                    "",
                ]
            ),
        )

    if args.analysis_only:
        if stage_outputs:
            _write_text(claude_output_path, stage_outputs[-1] + "\n")
        print(
            {
                **summary,
                **direction_summary,
                "session_id_file": str(session_id_file.resolve()),
                "transcript_path": str(transcript_path.resolve()),
                "claude_output_path": str(claude_output_path.resolve()),
                "analysis_skipped": analysis_exists,
                "direction_generation_skipped": True,
            }
        )
        return

    resume_directions = analysis_exists and session_id_file.exists() and not args.reset_session
    if not analysis_exists:
        resume_directions = True

    direction_output = _run_stage(
        session_id=session_id,
        resume=resume_directions,
        prompt_path=direction_prompt_path,
        startup_cwd=startup_cwd,
        add_dirs=add_dirs,
        conda_env_name=args.conda_env_name,
        timeout_seconds=args.timeout_seconds,
        session_name=session_name,
    )
    stage_outputs.append(direction_output)
    _write_text(claude_output_path, direction_output + "\n")

    if not direction_manifest_path.exists():
        raise RuntimeError(f"Claude Code finished, but direction manifest was not created: {direction_manifest_path}")
    if not direction_overview_path.exists():
        raise RuntimeError(f"Claude Code finished, but direction overview was not created: {direction_overview_path}")

    rendered_summary = render_solution_direction_prompts(
        problem_dir=args.problem_dir,
        output_root=output_root,
        manifest_path=direction_manifest_path,
        results_root=results_root,
        prompt_template_path=args.solver_direction_template,
    )

    _append_text(
        transcript_path,
        "\n".join(
            [
                "## direction_stage",
                "",
                f"- prompt_path: `{direction_prompt_path}`",
                f"- direction_manifest_path: `{direction_manifest_path}`",
                f"- direction_overview_path: `{direction_overview_path}`",
                f"- rendered_prompts_dir: `{rendered_summary['direction_prompts_dir']}`",
                "",
                "Claude output:",
                "```text",
                direction_output.rstrip(),
                "```",
                "",
            ]
        ),
    )

    print(
        {
            **summary,
            **direction_summary,
            **rendered_summary,
            "session_id_file": str(session_id_file.resolve()),
            "transcript_path": str(transcript_path.resolve()),
            "claude_output_path": str(claude_output_path.resolve()),
            "analysis_skipped": analysis_exists,
        }
    )


if __name__ == "__main__":
    main()
