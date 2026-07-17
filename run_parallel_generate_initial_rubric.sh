#!/usr/bin/env bash

set -euo pipefail

workers=0
analysis_root=""
config_root=""
startup_cwd=""
conda_env_name=""
dotenv_path=""
rubric_mode=""
max_rounds=""
timeout_seconds=""
reset_session=0
write_raw_response=0
stop_on_unchanged_report=1
run_flag=0
add_dirs=()

usage() {
  cat <<'EOF'
Usage:
  bash run_parallel_claude_solver_batch.sh [options] <problem_1> <problem_2> ...

Examples:
  bash run_parallel_claude_solver_batch.sh 高教社杯2021D
  bash run_parallel_claude_solver_batch.sh -j 4 --rubric-mode llm --run 高教社杯2021D
  bash run_parallel_claude_solver_batch.sh --analysis-root runs/problem_analysis_prompts "D:/custom_problem_dir"

Options:
  -j, --workers N                     Maximum parallel workers. Default: number of problems.
  --analysis-root DIR                 Passed through to claude_solver_batch.
  --config-root DIR                   Passed through to claude_solver_batch.
  --startup-cwd DIR                   Passed through to claude_solver_batch.
  --conda-env-name NAME               Passed through to claude_solver_batch.
  --dotenv-path PATH                  Passed through to claude_solver_batch.
  --rubric-mode MODE                  Passed through to claude_solver_batch.
  --max-rounds N                      Passed through to claude_solver_batch.
  --timeout-seconds N                 Passed through to claude_solver_batch.
  --run                               Passed through to claude_solver_batch.
  --reset-session                     Passed through to claude_solver_batch.
  --write-raw-response                Passed through to claude_solver_batch.
  --no-stop-on-unchanged-report       Passed through to claude_solver_batch.
  --add-dir DIR                       Passed through to claude_solver_batch. Repeatable.
  -h, --help                          Show this help.
EOF
}

problems=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    -j|--workers)
      workers="${2:-}"
      shift 2
      ;;
    --analysis-root)
      analysis_root="${2:-}"
      shift 2
      ;;
    --config-root)
      config_root="${2:-}"
      shift 2
      ;;
    --startup-cwd)
      startup_cwd="${2:-}"
      shift 2
      ;;
    --conda-env-name)
      conda_env_name="${2:-}"
      shift 2
      ;;
    --dotenv-path)
      dotenv_path="${2:-}"
      shift 2
      ;;
    --rubric-mode)
      rubric_mode="${2:-}"
      shift 2
      ;;
    --max-rounds)
      max_rounds="${2:-}"
      shift 2
      ;;
    --timeout-seconds)
      timeout_seconds="${2:-}"
      shift 2
      ;;
    --run)
      run_flag=1
      shift
      ;;
    --reset-session)
      reset_session=1
      shift
      ;;
    --write-raw-response)
      write_raw_response=1
      shift
      ;;
    --no-stop-on-unchanged-report)
      stop_on_unchanged_report=0
      shift
      ;;
    --add-dir)
      add_dirs+=("${2:-}")
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      problems+=("$1")
      shift
      ;;
  esac
done

if [[ ${#problems[@]} -eq 0 ]]; then
  usage
  exit 1
fi

if [[ "$workers" -le 0 ]]; then
  workers=${#problems[@]}
fi

run_one() {
  local problem="$1"
  local cmd=(
    python -m rubric_workflow.workflow.claude_solver_batch
    "$problem"
  )

  if [[ -n "$analysis_root" ]]; then
    cmd+=(--analysis-root "$analysis_root")
  fi
  if [[ -n "$config_root" ]]; then
    cmd+=(--config-root "$config_root")
  fi
  if [[ -n "$startup_cwd" ]]; then
    cmd+=(--startup-cwd "$startup_cwd")
  fi
  if [[ -n "$conda_env_name" ]]; then
    cmd+=(--conda-env-name "$conda_env_name")
  fi
  if [[ -n "$dotenv_path" ]]; then
    cmd+=(--dotenv-path "$dotenv_path")
  fi
  if [[ -n "$rubric_mode" ]]; then
    cmd+=(--rubric-mode "$rubric_mode")
  fi
  if [[ -n "$max_rounds" ]]; then
    cmd+=(--max-rounds "$max_rounds")
  fi
  if [[ -n "$timeout_seconds" ]]; then
    cmd+=(--timeout-seconds "$timeout_seconds")
  fi
  if [[ "$run_flag" -eq 1 ]]; then
    cmd+=(--run)
  fi
  if [[ "$reset_session" -eq 1 ]]; then
    cmd+=(--reset-session)
  fi
  if [[ "$write_raw_response" -eq 1 ]]; then
    cmd+=(--write-raw-response)
  fi
  if [[ "$stop_on_unchanged_report" -eq 0 ]]; then
    cmd+=(--no-stop-on-unchanged-report)
  fi
  if [[ ${#add_dirs[@]} -gt 0 ]]; then
    local add_dir
    for add_dir in "${add_dirs[@]}"; do
      cmd+=(--add-dir "$add_dir")
    done
  fi

  echo "[start] $problem"
  if "${cmd[@]}"; then
    echo "[ ok ] $problem"
  else
    echo "[fail] $problem" >&2
    return 1
  fi
}

pids=()
failures=0

for problem in "${problems[@]}"; do
  run_one "$problem" &
  pids+=("$!")

  while [[ ${#pids[@]} -ge $workers ]]; do
    if ! wait "${pids[0]}"; then
      failures=1
    fi
    pids=("${pids[@]:1}")
  done
done

for pid in "${pids[@]}"; do
  if ! wait "$pid"; then
    failures=1
  fi
done

exit "$failures"
