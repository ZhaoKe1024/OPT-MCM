from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import subprocess
import tomllib
import uuid
from dataclasses import dataclass
from pathlib import Path
from shutil import which

from rubric_workflow.workflow.single_pass_iterative import run_single_pass_iteration


def _read_toml(path: str | Path) -> dict:
    return tomllib.loads(Path(path).read_text(encoding="utf-8"))


def _read_text(path: str | Path) -> str:
    return Path(path).read_text(encoding="utf-8")


def _write_text(path: str | Path, text: str) -> None:
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(text, encoding="utf-8")


def _append_text(path: str | Path, text: str) -> None:
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with file_path.open("a", encoding="utf-8") as handle:
        handle.write(text)


def _write_optional_text(path: str | Path, text: str | None) -> None:
    _write_text(path, "" if text is None else text)


def _hash_file(path: str | Path) -> str | None:
    file_path = Path(path)
    if not file_path.exists():
        return None
    return hashlib.sha256(file_path.read_bytes()).hexdigest()


def _resolve_claude_command() -> str:
    for candidate in ("claude.cmd", "claude"):
        resolved = which(candidate)
        if resolved:
            return resolved
    raise RuntimeError("Could not find claude executable in PATH.")


def _resolve_conda_command() -> str:
    resolved = which("conda")
    if not resolved:
        raise RuntimeError("Could not find conda executable in PATH.")
    return resolved


def _prepare_session_id(path: str | Path, reset: bool) -> str:
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    if file_path.exists() and not reset:
        return file_path.read_text(encoding="utf-8").strip()
    session_id = str(uuid.uuid4())
    file_path.write_text(session_id + "\n", encoding="utf-8")
    return session_id


def _run_claude_prompt(
    *,
    conda_cmd: str,
    conda_env_name: str,
    claude_cmd: str,
    session_id: str,
    prompt_text: str,
    timeout_seconds: int,
    resume: bool,
    cwd: Path,
    add_dirs: list[str],
    session_name: str,
) -> tuple[str, subprocess.CompletedProcess[str], list[str]]:
    cwd.mkdir(parents=True, exist_ok=True)
    claude_args = [
        claude_cmd,
        "-p",
        "--output-format",
        "text",
        "--dangerously-skip-permissions",
        "-n",
        session_name,
    ]
    for add_dir in add_dirs:
        claude_args.extend(["--add-dir", add_dir])
    if resume:
        claude_args.extend(["--resume", session_id])
    else:
        claude_args.extend(["--session-id", session_id])

    command = [
        conda_cmd,
        "run",
        "--no-capture-output",
        "-n",
        conda_env_name,
        "--",
        *claude_args,
    ]

    result = subprocess.run(
        command,
        cwd=str(cwd),
        input=prompt_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=timeout_seconds,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"Claude Code failed for {session_name}: exit={result.returncode}, stderr={result.stderr.strip()}"
        )
    return result.stdout.strip(), result, command


@dataclass(slots=True)
class BranchAutomationSpec:
    branch_id: str
    branch_family: str
    initial_prompt_path: Path
    problem_analysis_path: Path
    initial_rubric_path: Path
    solution_report_path: Path
    output_root: Path
    workspace_dir: Path
    session_id_file: Path
    transcript_path: Path
    claude_output_path: Path
    cli_stdout_path: Path
    cli_stderr_path: Path
    cli_command_path: Path
    cli_exit_code_path: Path
    startup_cwd: Path
    conda_env_name: str
    problem_id: str | None
    max_rounds: int
    timeout_seconds: int
    dotenv_path: Path
    write_raw_response: bool
    stop_on_unchanged_report: bool
    add_dirs: list[str]


@dataclass(slots=True)
class BranchRunResult:
    branch_id: str
    status: str
    rounds_completed: int
    solution_report_exists: bool
    transcript_path: str
    solution_report_path: str
    final_rubric_path: str | None = None
    final_evaluation_path: str | None = None
    final_feedback_path: str | None = None
    error: str | None = None


def _build_specs(config_path: str | Path) -> list[BranchAutomationSpec]:
    config_file = Path(config_path).resolve()
    config = _read_toml(config_file)
    config_root = config_file.parent
    defaults = config.get("defaults", {})
    base_dir = (config_root / str(defaults.get("base_dir", "../.."))).resolve()
    common_add_dirs = [str((base_dir / path).resolve()) for path in defaults.get("add_dirs", [])]

    specs: list[BranchAutomationSpec] = []
    for item in config["branches"]:
        output_root = (base_dir / str(item["output_root"])).resolve()
        automation_root = output_root / "claude_automation"
        workspace_dir_value = item.get("workspace_dir")
        workspace_dir = output_root if workspace_dir_value is None else (base_dir / str(workspace_dir_value)).resolve()
        local_add_dirs = [str((base_dir / path).resolve()) for path in item.get("add_dirs", [])]
        specs.append(
            BranchAutomationSpec(
                branch_id=str(item["branch_id"]),
                branch_family=str(item["branch_family"]),
                initial_prompt_path=(base_dir / str(item["initial_prompt_path"])).resolve(),
                problem_analysis_path=(base_dir / str(item["problem_analysis_path"])).resolve(),
                initial_rubric_path=(base_dir / str(item["initial_rubric_path"])).resolve(),
                solution_report_path=(base_dir / str(item["solution_report_path"])).resolve(),
                output_root=output_root,
                workspace_dir=workspace_dir,
                session_id_file=(automation_root / "claude_session_id.txt").resolve(),
                transcript_path=(automation_root / "claude_transcript.md").resolve(),
                claude_output_path=(automation_root / "claude_last_output.md").resolve(),
                cli_stdout_path=(automation_root / "claude_stdout.txt").resolve(),
                cli_stderr_path=(automation_root / "claude_stderr.txt").resolve(),
                cli_command_path=(automation_root / "claude_command.txt").resolve(),
                cli_exit_code_path=(automation_root / "claude_exit_code.txt").resolve(),
                startup_cwd=(base_dir / str(item.get("startup_cwd", defaults.get("startup_cwd", ".")))).resolve(),
                conda_env_name=str(item.get("conda_env_name", defaults.get("conda_env_name", "mathmodel"))),
                problem_id=str(item["problem_id"]) if "problem_id" in item else defaults.get("problem_id"),
                max_rounds=int(item.get("max_rounds", defaults.get("max_rounds", 3))),
                timeout_seconds=int(item.get("timeout_seconds", defaults.get("timeout_seconds", 7200))),
                dotenv_path=(base_dir / str(item.get("dotenv_path", defaults.get("dotenv_path", ".env")))).resolve(),
                write_raw_response=bool(item.get("write_raw_response", defaults.get("write_raw_response", False))),
                stop_on_unchanged_report=bool(
                    item.get("stop_on_unchanged_report", defaults.get("stop_on_unchanged_report", True))
                ),
                add_dirs=common_add_dirs + local_add_dirs,
            )
        )
    return specs


class ClaudeSolverIterativeRunner:
    def __init__(self, spec: BranchAutomationSpec, conda_cmd: str, claude_cmd: str, reset_session: bool) -> None:
        self.spec = spec
        self.conda_cmd = conda_cmd
        self.claude_cmd = claude_cmd
        self.session_id = _prepare_session_id(spec.session_id_file, reset=reset_session)

    def _resolve_solution_report_path(self) -> Path | None:
        candidates = [
            self.spec.solution_report_path,
            self.spec.workspace_dir / "solution_report.md",
        ]
        for candidate in candidates:
            if candidate.exists():
                if candidate != self.spec.solution_report_path:
                    self._append_status(f"Info: using fallback solution report path: {candidate}")
                return candidate
        return None

    def _write_cli_diagnostics(self, command: list[str], result: subprocess.CompletedProcess[str]) -> None:
        _write_text(self.spec.cli_command_path, " ".join(command) + "\n")
        _write_optional_text(self.spec.cli_stdout_path, result.stdout)
        _write_optional_text(self.spec.cli_stderr_path, result.stderr)
        _write_text(self.spec.cli_exit_code_path, f"{result.returncode}\n")

    async def run(self) -> BranchRunResult:
        try:
            return await self._run_impl()
        except Exception as exc:
            self._append_status(f"Failed: {exc}")
            return BranchRunResult(
                branch_id=self.spec.branch_id,
                status="failed",
                rounds_completed=0,
                solution_report_exists=self.spec.solution_report_path.exists(),
                transcript_path=str(self.spec.transcript_path),
                solution_report_path=str(self.spec.solution_report_path),
                error=str(exc),
            )

    async def _run_impl(self) -> BranchRunResult:
        self.spec.output_root.mkdir(parents=True, exist_ok=True)
        self.spec.workspace_dir.mkdir(parents=True, exist_ok=True)
        self._write_header()

        current_rubric_path = self.spec.initial_rubric_path
        solver_prompt_path = self.spec.initial_prompt_path
        resume = False
        rounds_completed = 0
        final_status = "completed"
        final_rubric_path: str | None = None
        final_evaluation_path: str | None = None
        final_feedback_path: str | None = None

        for round_index in range(1, self.spec.max_rounds + 1):
            report_path_before = self._resolve_solution_report_path() or self.spec.solution_report_path
            report_hash_before = _hash_file(report_path_before)
            claude_output, completed_process, command = await asyncio.to_thread(
                _run_claude_prompt,
                conda_cmd=self.conda_cmd,
                conda_env_name=self.spec.conda_env_name,
                claude_cmd=self.claude_cmd,
                session_id=self.session_id,
                prompt_text=_read_text(solver_prompt_path),
                timeout_seconds=self.spec.timeout_seconds,
                resume=resume,
                cwd=self.spec.startup_cwd,
                add_dirs=self.spec.add_dirs,
                session_name=self.spec.branch_id,
            )
            self._write_cli_diagnostics(command, completed_process)
            resume = True
            _write_text(self.spec.claude_output_path, claude_output + "\n")

            report_path_used = self._resolve_solution_report_path()
            if report_path_used is None:
                raise RuntimeError(
                    f"Claude Code finished for {self.spec.branch_id}, but solution report was not created: "
                    f"{self.spec.solution_report_path}"
                )

            report_hash_after = _hash_file(report_path_used)
            self._append_solver_round(round_index, solver_prompt_path, claude_output, report_hash_after)

            eval_root = self.spec.output_root / "claude_automation" / f"round_{round_index:02d}" / "evaluation"
            iteration_result = await asyncio.to_thread(
                run_single_pass_iteration,
                problem_analysis_path=self.spec.problem_analysis_path,
                rubric_path=current_rubric_path,
                solution_report_path=report_path_used,
                output_dir=eval_root,
                branch_id=self.spec.branch_id,
                branch_family=self.spec.branch_family,
                problem_id=self.spec.problem_id,
                dotenv_path=self.spec.dotenv_path,
                write_raw_response=self.spec.write_raw_response,
            )
            self._append_evaluation_round(round_index, iteration_result)
            current_rubric_path = Path(iteration_result["refined_rubric_path"]).resolve()
            final_rubric_path = str(current_rubric_path)
            final_evaluation_path = iteration_result["evaluation_path"]
            final_feedback_path = iteration_result["feedback_path"]
            rounds_completed = round_index

            if round_index >= self.spec.max_rounds:
                self._append_status(f"Stopped: reached max_rounds={self.spec.max_rounds}.")
                final_status = "stopped_max_rounds"
                break

            if self.spec.stop_on_unchanged_report and report_hash_before is not None and report_hash_before == report_hash_after:
                self._append_status("Stopped: solution_report.md hash did not change after Claude Code run.")
                final_status = "stopped_unchanged_report"
                break

            solver_prompt_path = Path(iteration_result["feedback_path"]).resolve()

        return BranchRunResult(
            branch_id=self.spec.branch_id,
            status=final_status,
            rounds_completed=rounds_completed,
            solution_report_exists=(self._resolve_solution_report_path() is not None),
            transcript_path=str(self.spec.transcript_path),
            solution_report_path=str(self._resolve_solution_report_path() or self.spec.solution_report_path),
            final_rubric_path=final_rubric_path,
            final_evaluation_path=final_evaluation_path,
            final_feedback_path=final_feedback_path,
        )

    def _write_header(self) -> None:
        header = "\n".join(
            [
                f"# {self.spec.branch_id}",
                "",
                f"- session_id: `{self.session_id}`",
                f"- initial_prompt_path: `{self.spec.initial_prompt_path}`",
                f"- solution_report_path: `{self.spec.solution_report_path}`",
                f"- output_root: `{self.spec.output_root}`",
                f"- workspace_dir: `{self.spec.workspace_dir}`",
                f"- startup_cwd: `{self.spec.startup_cwd}`",
                f"- conda_env_name: `{self.spec.conda_env_name}`",
                "",
            ]
        )
        _write_text(self.spec.transcript_path, header)

    def _append_solver_round(self, round_index: int, solver_prompt_path: Path, claude_output: str, report_hash: str | None) -> None:
        body = "\n".join(
            [
                f"## round_{round_index:02d}_solver",
                "",
                f"- prompt_path: `{solver_prompt_path}`",
                f"- solution_report_sha256: `{report_hash or 'missing'}`",
                "",
                "Claude output:",
                "```text",
                claude_output.rstrip(),
                "```",
                "",
            ]
        )
        _append_text(self.spec.transcript_path, body)

    def _append_evaluation_round(self, round_index: int, iteration_result: dict) -> None:
        body = "\n".join(
            [
                f"## round_{round_index:02d}_evaluation",
                "",
                f"- refined_rubric_path: `{iteration_result['refined_rubric_path']}`",
                f"- evaluation_path: `{iteration_result['evaluation_path']}`",
                f"- feedback_path: `{iteration_result['feedback_path']}`",
                "",
            ]
        )
        _append_text(self.spec.transcript_path, body)

    def _append_status(self, message: str) -> None:
        _append_text(self.spec.transcript_path, "\n" + message + "\n")


def _write_run_summary(config_path: str | Path, results: list[BranchRunResult]) -> Path:
    summary_path = Path(config_path).with_suffix(".run_summary.json")
    payload = {
        "config_path": str(Path(config_path).resolve()),
        "branch_results": [
            {
                "branch_id": item.branch_id,
                "status": item.status,
                "rounds_completed": item.rounds_completed,
                "solution_report_exists": item.solution_report_exists,
                "transcript_path": item.transcript_path,
                "solution_report_path": item.solution_report_path,
                "final_rubric_path": item.final_rubric_path,
                "final_evaluation_path": item.final_evaluation_path,
                "final_feedback_path": item.final_feedback_path,
                "error": item.error,
            }
            for item in results
        ],
    }
    payload["counts"] = {
        "total": len(results),
        "successful": sum(1 for item in results if item.status != "failed"),
        "failed": sum(1 for item in results if item.status == "failed"),
        "with_round_output": sum(1 for item in results if item.rounds_completed > 0),
        "with_solution_report": sum(1 for item in results if item.solution_report_exists),
    }
    summary_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return summary_path


async def run_claude_solver_iterations(config_path: str | Path, reset_session: bool = False) -> list[BranchRunResult]:
    specs = _build_specs(config_path)
    conda_cmd = _resolve_conda_command()
    claude_cmd = _resolve_claude_command()
    runners = [
        ClaudeSolverIterativeRunner(
            spec=spec,
            conda_cmd=conda_cmd,
            claude_cmd=claude_cmd,
            reset_session=reset_session,
        )
        for spec in specs
    ]
    results = await asyncio.gather(*[runner.run() for runner in runners])
    _write_run_summary(config_path, results)
    if all(item.status == "failed" for item in results):
        raise RuntimeError(f"All branches failed for config: {Path(config_path).resolve()}")
    return results


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True)
    parser.add_argument("--reset-session", action="store_true")
    args = parser.parse_args()

    asyncio.run(run_claude_solver_iterations(args.config, reset_session=args.reset_session))


if __name__ == "__main__":
    main()
