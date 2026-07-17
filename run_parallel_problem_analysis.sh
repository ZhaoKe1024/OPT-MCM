#!/usr/bin/env bash

set -euo pipefail

workers=0
output_base=""

usage() {
  cat <<'EOF'
Usage:
  bash run_parallel_problem_analysis.sh [-j WORKERS] [--output-base DIR] <problem_dir_1> <problem_dir_2> ...

Examples:
  bash run_parallel_problem_analysis.sh "D:/problem1" "D:/problem2"
  bash run_parallel_problem_analysis.sh -j 4 --output-base runs/problem_analysis_prompts "D:/problem1" "D:/problem2"
EOF
}

problem_dirs=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    -j|--workers)
      workers="${2:-}"
      shift 2
      ;;
    --output-base)
      output_base="${2:-}"
      shift 2
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      problem_dirs+=("$1")
      shift
      ;;
  esac
done

if [[ ${#problem_dirs[@]} -eq 0 ]]; then
  usage
  exit 1
fi

if [[ "$workers" -le 0 ]]; then
  workers=${#problem_dirs[@]}
fi

run_one() {
  local problem_dir="$1"
  local cmd=(
    python -m rubric_workflow.workflow.problem_analysis_prompt
    --problem-dir "$problem_dir"
  )

  if [[ -n "$output_base" ]]; then
    local problem_name
    problem_name="$(basename "$problem_dir")"
    cmd+=(--output-root "$output_base/$problem_name")
  fi

  echo "[start] $problem_dir"
  if "${cmd[@]}"; then
    echo "[ ok ] $problem_dir"
  else
    echo "[fail] $problem_dir" >&2
    return 1
  fi
}

pids=()
failures=0

for problem_dir in "${problem_dirs[@]}"; do
  run_one "$problem_dir" &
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
