#!/usr/bin/env bash

set -u

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$script_dir"

workers=0
poll_interval=300
python_bin="python"
results_root="runs/results"
log_dir="runs/logs/aggregated_refined_rubric_parallel"
min_round=2
output_prefix="aggregated_refined_rubric"
dotenv_path=""
enable_audit=0

default_problems=(
  "CPMCM2014E" 
  "CPMCM2016A" 
  "CPMCM2017F" 
  "CPMCM2018F" 
  "高教社杯2014C" 
  "高教社杯2015D" 
  "高教社杯2017B" 
  "高教社杯2017D" 
  "高教社杯2018B" 
  "高教社杯2018D" 
  "高教社杯2019C"
)

usage() {
  cat <<'EOF'
Usage:
  bash run_parallel_aggregated_refined_rubric.sh [options] [problem_name ...]

Examples:
  bash run_parallel_aggregated_refined_rubric.sh
  bash run_parallel_aggregated_refined_rubric.sh -j 3
  bash run_parallel_aggregated_refined_rubric.sh --enable-audit 高教社杯2020C 高教社杯2021C

Options:
  -j, --workers N         Maximum parallel workers. Default: all tasks.
  --poll-interval SEC     Seconds between status refreshes. Default: 10.
  --python BIN            Python executable. Default: python
  --results-root DIR      Results root directory. Default: runs/results
  --log-dir DIR           Per-problem log directory.
                          Default: runs/logs/aggregated_refined_rubric_parallel
  --min-round N           Passed to build_aggregated_refined_rubric_with_llm.py
                          Default: 2
  --output-prefix PREFIX  Output prefix passed through. Default: aggregated_refined_rubric
  --dotenv PATH           Optional dotenv path passed through.
  --enable-audit          Enable the extra LLM audit pass.
  -h, --help              Show this help.

If no problem names are provided, the script runs:
  高教社杯2020C 高教社杯2020E 高教社杯2021C 高教社杯2023C 高教社杯2023D 高教社杯2024C
EOF
}

problems=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    -j|--workers)
      workers="${2:-}"
      shift 2
      ;;
    --poll-interval)
      poll_interval="${2:-}"
      shift 2
      ;;
    --python)
      python_bin="${2:-}"
      shift 2
      ;;
    --results-root)
      results_root="${2:-}"
      shift 2
      ;;
    --log-dir)
      log_dir="${2:-}"
      shift 2
      ;;
    --min-round)
      min_round="${2:-}"
      shift 2
      ;;
    --output-prefix)
      output_prefix="${2:-}"
      shift 2
      ;;
    --dotenv)
      dotenv_path="${2:-}"
      shift 2
      ;;
    --enable-audit)
      enable_audit=1
      shift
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
  problems=("${default_problems[@]}")
fi

if [[ "$workers" -le 0 ]]; then
  workers=${#problems[@]}
fi

if [[ "$poll_interval" -le 0 ]]; then
  echo "poll interval must be > 0" >&2
  exit 1
fi

mkdir -p "$log_dir"

declare -a statuses
declare -a pids
declare -a start_times
declare -a end_times
declare -a log_paths
declare -a results_dirs
declare -a return_codes
declare -A pid_to_index

total=${#problems[@]}
completed=0
running=0
next_to_launch=0
overall_failure=0

timestamp() {
  date '+%F %T'
}

elapsed_fmt() {
  local start_ts="$1"
  local end_ts="$2"
  local delta=$((end_ts - start_ts))
  local h=$((delta / 3600))
  local m=$(((delta % 3600) / 60))
  local s=$((delta % 60))
  printf '%02d:%02d:%02d' "$h" "$m" "$s"
}

emit_report() {
  local pending_count=0
  local running_count=0
  local success_count=0
  local failed_count=0
  local i

  for ((i = 0; i < total; i++)); do
    case "${statuses[$i]}" in
      PENDING) ((pending_count+=1)) ;;
      RUNNING) ((running_count+=1)) ;;
      SUCCESS) ((success_count+=1)) ;;
      FAILED) ((failed_count+=1)) ;;
    esac
  done

  echo
  echo "[$(timestamp)] pending=${pending_count} running=${running_count} success=${success_count} failed=${failed_count}"
  for ((i = 0; i < total; i++)); do
    local problem="${problems[$i]}"
    local status="${statuses[$i]}"
    local info=""
    local log_path="${log_paths[$i]}"
    local start_ts="${start_times[$i]}"
    local end_ts="${end_times[$i]}"

    if [[ "$status" == "RUNNING" ]]; then
      info="elapsed=$(elapsed_fmt "$start_ts" "$(date +%s)")"
    elif [[ "$status" == "SUCCESS" || "$status" == "FAILED" ]]; then
      info="duration=$(elapsed_fmt "$start_ts" "$end_ts") rc=${return_codes[$i]}"
    fi

    if [[ -n "$log_path" ]]; then
      echo "  [$status] $problem $info log=$log_path"
    else
      echo "  [$status] $problem $info"
    fi
  done
}

cleanup_children() {
  local pid
  for pid in "${pids[@]}"; do
    if [[ -n "${pid:-}" ]] && kill -0 "$pid" 2>/dev/null; then
      kill "$pid" 2>/dev/null || true
    fi
  done
}

trap cleanup_children INT TERM

for ((i = 0; i < total; i++)); do
  statuses[$i]="PENDING"
  pids[$i]=""
  start_times[$i]=0
  end_times[$i]=0
  return_codes[$i]=""
  results_dirs[$i]="$results_root/${problems[$i]}"
  log_paths[$i]="$log_dir/${problems[$i]}.log"

  if [[ ! -d "${results_dirs[$i]}" ]]; then
    statuses[$i]="FAILED"
    return_codes[$i]=97
    start_times[$i]=$(date +%s)
    end_times[$i]="${start_times[$i]}"
    ((completed+=1))
    overall_failure=1
    echo "[$(timestamp)] missing results directory: ${results_dirs[$i]}" >&2
  fi
done

start_task() {
  local idx="$1"
  local problem="${problems[$idx]}"
  local results_dir="${results_dirs[$idx]}"
  local log_path="${log_paths[$idx]}"
  local -a cmd=(
    "$python_bin"
    "scripts/build_aggregated_refined_rubric_with_llm.py"
    "$results_dir"
    "--min-round"
    "$min_round"
    "--output-prefix"
    "$output_prefix"
  )

  if [[ -n "$dotenv_path" ]]; then
    cmd+=("--dotenv" "$dotenv_path")
  fi
  if [[ "$enable_audit" -eq 1 ]]; then
    cmd+=("--enable-audit")
  fi

  start_times[$idx]=$(date +%s)
  statuses[$idx]="RUNNING"

  (
    echo "[start] $(timestamp)"
    printf '[command]'
    printf ' %q' "${cmd[@]}"
    printf '\n'
    PYTHONUNBUFFERED=1 "${cmd[@]}"
  ) >"$log_path" 2>&1 &

  local pid=$!
  pids[$idx]="$pid"
  pid_to_index["$pid"]="$idx"
  ((running+=1))
  echo "[$(timestamp)] launched $problem pid=$pid log=$log_path"
}

reap_finished() {
  local changed=0
  local pid
  for pid in "${pids[@]}"; do
    if [[ -z "${pid:-}" ]]; then
      continue
    fi
    if kill -0 "$pid" 2>/dev/null; then
      continue
    fi

    local idx="${pid_to_index[$pid]}"
    wait "$pid"
    local rc=$?
    unset 'pid_to_index[$pid]'
    pids[$idx]=""
    end_times[$idx]=$(date +%s)
    return_codes[$idx]="$rc"

    local output_file="${results_dirs[$idx]}/${output_prefix}.json"
    if [[ "$rc" -eq 0 && -f "$output_file" ]]; then
      statuses[$idx]="SUCCESS"
      echo "[$(timestamp)] finished ${problems[$idx]} rc=0 output=$output_file"
    else
      statuses[$idx]="FAILED"
      overall_failure=1
      if [[ "$rc" -eq 0 ]]; then
        return_codes[$idx]=98
        echo "[$(timestamp)] failed ${problems[$idx]} missing output file: $output_file" >&2
      else
        echo "[$(timestamp)] failed ${problems[$idx]} rc=$rc log=${log_paths[$idx]}" >&2
      fi
    fi

    ((running-=1))
    ((completed+=1))
    changed=1
  done
  [[ "$changed" -eq 1 ]]
}

launch_ready_tasks() {
  while ((running < workers && next_to_launch < total)); do
    if [[ "${statuses[$next_to_launch]}" == "PENDING" ]]; then
      start_task "$next_to_launch"
    fi
    ((next_to_launch+=1))
  done
}

last_report_at=0
emit_report
last_report_at=$(date +%s)

while ((completed < total)); do
  launch_ready_tasks

  changed=0
  if reap_finished; then
    changed=1
  fi

  now_ts=$(date +%s)
  if ((changed == 1 || now_ts - last_report_at >= poll_interval)); then
    emit_report
    last_report_at=$now_ts
  fi

  if ((completed < total)); then
    sleep 1
  fi
done

if ((completed > 0)); then
  now_ts=$(date +%s)
  if ((now_ts - last_report_at >= 1)); then
    emit_report
  fi
fi

if [[ "$overall_failure" -ne 0 ]]; then
  echo "[$(timestamp)] completed with failures"
  exit 1
fi

echo "[$(timestamp)] all tasks completed successfully"
