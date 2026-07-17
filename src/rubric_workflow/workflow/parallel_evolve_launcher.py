from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
import tomllib
from dataclasses import dataclass
from pathlib import Path


DEFAULT_CONFIGS = [
    "configs/workflows/claude_solver_iterative_CPMCM2021F.toml",
    "configs/workflows/claude_solver_iterative_CPMCM2022B.toml",
    "configs/workflows/claude_solver_iterative_CPMCM2022C.toml",
    "configs/workflows/claude_solver_iterative_CPMCM2022D.toml",
    "configs/workflows/claude_solver_iterative_CPMCM2023C.toml",
    "configs/workflows/claude_solver_iterative_CPMCM2023D.toml",
    "configs/workflows/claude_solver_iterative_CPMCM2024A.toml",
]


@dataclass(slots=True)
class JobSpec:
    config_path: Path
    problem_name: str
    report_paths: list[Path]
    log_path: Path
    summary_path: Path


@dataclass(slots=True)
class ActiveJob:
    spec: JobSpec
    process: subprocess.Popen[str]
    log_handle: object


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _print_banner(title: str) -> None:
    print(f"\n== {title} ==")


def _shell_quote(text: str) -> str:
    if not text:
        return "''"
    if all(ch.isalnum() or ch in "._-/:\\" for ch in text):
        return text
    return "'" + text.replace("'", "'\"'\"'") + "'"


def _summary_has_success(summary_path: Path) -> bool:
    if not summary_path.is_file():
        return False
    data = json.loads(summary_path.read_text(encoding="utf-8"))
    counts = data.get("counts", {})
    return any(int(counts.get(key, 0)) > 0 for key in ("successful", "with_round_output", "with_solution_report"))


def _verify_reports(report_paths: list[Path]) -> bool:
    return all(path.is_file() for path in report_paths)


def _terminate_process_tree(proc: subprocess.Popen[str]) -> None:
    if proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    else:
        os.killpg(proc.pid, signal.SIGTERM)


def _build_specs(configs: list[str], log_root: str, timestamp: str, root: Path) -> tuple[list[JobSpec], Path]:
    config_list = configs or DEFAULT_CONFIGS
    run_log_dir = (root / log_root / timestamp).resolve()
    run_log_dir.mkdir(parents=True, exist_ok=True)

    specs: list[JobSpec] = []
    for config in config_list:
        config_path = (root / config).resolve()
        if not config_path.is_file():
            raise FileNotFoundError(f"Config not found: {config}")

        data = tomllib.loads(config_path.read_text(encoding="utf-8"))
        defaults = data.get("defaults", {})
        base_dir = (config_path.parent / str(defaults.get("base_dir", "../.."))).resolve()
        problem_name = str(data.get("problem_id") or config_path.stem.removeprefix("claude_solver_iterative_"))
        report_paths = [(base_dir / str(branch["solution_report_path"])).resolve() for branch in data["branches"]]
        safe_name = (
            problem_name.replace(" ", "_")
            .replace("/", "_")
            .replace("\\", "_")
            .replace(":", "_")
        )
        specs.append(
            JobSpec(
                config_path=config_path,
                problem_name=problem_name,
                report_paths=report_paths,
                log_path=run_log_dir / f"{safe_name}.log",
                summary_path=config_path.with_suffix(".run_summary.json"),
            )
        )

    if not specs:
        raise RuntimeError("No configs resolved.")
    return specs, run_log_dir


def _launch_job(spec: JobSpec, python_bin: str, reset_session: bool, cwd: Path) -> ActiveJob:
    cmd = [
        python_bin,
        "-m",
        "rubric_workflow.workflow.claude_solver_iterative",
        "--config",
        str(spec.config_path),
    ]
    if reset_session:
        cmd.append("--reset-session")

    print(f"[start] {spec.problem_name:<20} | log={spec.log_path.relative_to(cwd)}")
    log_handle = spec.log_path.open("w", encoding="utf-8")
    log_handle.write(f"[meta] started_at={time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    log_handle.write(f"[meta] problem={spec.problem_name}\n")
    log_handle.write(f"[meta] config={spec.config_path}\n")
    log_handle.write("[meta] command=")
    log_handle.write(" ".join(_shell_quote(part) for part in cmd))
    log_handle.write("\n\n")
    log_handle.flush()

    creationflags = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
    process = subprocess.Popen(
        cmd,
        cwd=str(cwd),
        stdout=log_handle,
        stderr=subprocess.STDOUT,
        text=True,
        creationflags=creationflags,
    )
    return ActiveJob(spec=spec, process=process, log_handle=log_handle)


def _collect_job(job: ActiveJob, cwd: Path) -> tuple[bool, bool]:
    returncode = job.process.poll()
    if returncode is None:
        return False, False

    job.log_handle.flush()
    job.log_handle.close()
    spec = job.spec
    log_display = spec.log_path.relative_to(cwd)

    if returncode == 0:
        if _summary_has_success(spec.summary_path):
            print(
                f"[ ok ] {spec.problem_name:<20} | pid={job.process.pid} | partial_or_full_success "
                f"| summary={spec.summary_path} | log={log_display}"
            )
            return True, True
        if _verify_reports(spec.report_paths):
            print(f"[ ok ] {spec.problem_name:<20} | pid={job.process.pid} | log={log_display}")
            return True, True
        print(
            f"[fail] {spec.problem_name:<20} | pid={job.process.pid} | no successful branch recorded "
            f"| summary={spec.summary_path} | log={log_display}",
            file=sys.stderr,
        )
        return True, False

    print(
        f"[fail] {spec.problem_name:<20} | pid={job.process.pid} | exit={returncode} "
        f"| summary={spec.summary_path} | log={log_display}",
        file=sys.stderr,
    )
    return True, False


def _print_summary(specs: list[JobSpec], run_log_dir: Path, cwd: Path, workers: int, succeeded: int, failed: int) -> None:
    _print_banner("Run Summary")
    print(f"log_dir   : {run_log_dir.relative_to(cwd)}")
    print(f"workers   : {workers}")
    print(f"configs   : {len(specs)}")
    print(f"succeeded : {succeeded}")
    print(f"failed    : {failed}")
    print()
    for spec in specs:
        print(f" - {spec.problem_name:<20} | log={spec.log_path.relative_to(cwd)} | summary={spec.summary_path}")


def run(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("configs", nargs="*")
    parser.add_argument("-j", "--workers", type=int, default=7)
    parser.add_argument("--python", dest="python_bin", default=os.environ.get("PYTHON_BIN", "python"))
    parser.add_argument("--no-reset-session", action="store_true")
    parser.add_argument("--poll-interval", type=int, default=5)
    parser.add_argument("--log-root", default="runs/launcher_logs")
    args = parser.parse_args(argv)

    if args.workers <= 0:
        raise SystemExit("[error] --workers must be a positive integer")
    if args.poll_interval <= 0:
        raise SystemExit("[error] --poll-interval must be a positive integer")

    root = _repo_root()
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    specs, run_log_dir = _build_specs(args.configs, args.log_root, timestamp, root)
    reset_session = not args.no_reset_session

    _print_banner("Launcher")
    print(f"python    : {args.python_bin}")
    print(f"workers   : {args.workers}")
    print(f"configs   : {len(specs)}")
    print(f"log_dir   : {run_log_dir.relative_to(root)}")
    print(f"reset     : {'yes' if reset_session else 'no'}")
    print()

    succeeded = 0
    failed = 0
    pending = list(specs)
    active: list[ActiveJob] = []

    try:
        while pending or active:
            while pending and len(active) < args.workers:
                active.append(_launch_job(pending.pop(0), args.python_bin, reset_session, root))

            next_active: list[ActiveJob] = []
            found_finished = False
            for job in active:
                finished, ok = _collect_job(job, root)
                if finished:
                    found_finished = True
                    if ok:
                        succeeded += 1
                    else:
                        failed += 1
                else:
                    next_active.append(job)
            active = next_active

            if active and not found_finished:
                time.sleep(args.poll_interval)
    except KeyboardInterrupt:
        print("\n[warn] Interrupt received. Stopping active jobs...")
        for job in active:
            _terminate_process_tree(job.process)
            job.log_handle.close()
        return 130

    _print_summary(specs, run_log_dir, root, args.workers, succeeded, failed)
    return 1 if failed > 0 else 0


def main() -> None:
    raise SystemExit(run())


if __name__ == "__main__":
    main()
