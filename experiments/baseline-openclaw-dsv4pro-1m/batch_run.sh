#!/bin/bash
# OpenClaw 1M context baseline batch — 2 problems at a time, solve then score
set -uo pipefail

PROJECT="/root/data/moved/rubric_workflow_llm_modules"
EXPROOT="${PROJECT}/experiments/baseline-openclaw-dsv4pro-1m"
PYTHON="/opt/conda/bin/python3"
THINKING="high"
TIMEOUT=7200

QUEUE=(
  CUMCM2020B CUMCM2020C
  CUMCM2020E CUMCM2021B
  CUMCM2021C CUMCM2021D
  CUMCM2022E CUMCM2023C
  CUMCM2023D CUMCM2024B
  CUMCM2024C CUMCM2025A
  CUMCM2025C CUMCM2025D
  CPMCM2017C CPMCM2017E
  CPMCM2021F CPMCM2022B
  CPMCM2022C CPMCM2022D
  CPMCM2023C CPMCM2023D
  CPMCM2024A CPMCM2014E
  CPMCM2016A CPMCM2017F
  CPMCM2018F CUMCM2014C
  CUMCM2015D CUMCM2017B
  CUMCM2017D CUMCM2018B
  CUMCM2018D CUMCM2019C
)

agent_id() { echo "ocl1m-$(echo $1 | sed 's/CUMCM//' | tr 'A-Z' 'a-z')"; }
session_id() { echo "$(echo $1 | sed 's/CUMCM//' | tr 'A-Z' 'a-z')-$(date +%m%d%H%M)"; }

solve_and_score() {
  local PROBLEM="$1"
  local EXPDIR="${EXPROOT}/${PROBLEM}"
  local AGENT=$(agent_id "${PROBLEM}")
  local SESSION=$(session_id "${PROBLEM}")
  local LOG="${EXPDIR}/meta/solve.log"

  echo "[${PROBLEM}] $(date +%H:%M:%S) Starting (agent=${AGENT})..." | tee "${LOG}"

  cd "${EXPDIR}"
  openclaw agent --local \
    --agent "${AGENT}" \
    --session-id "${SESSION}" \
    -m "$(cat "${EXPDIR}/prompt.md")" \
    --thinking "${THINKING}" \
    --timeout "${TIMEOUT}" \
    >> "${LOG}" 2>&1

  echo "[${PROBLEM}] $(date +%H:%M:%S) Solve done. Scoring..." | tee -a "${LOG}"

  local REPORT="${EXPDIR}/output/results/solution_report.md"
  if [ ! -f "${REPORT}" ]; then
    echo "[${PROBLEM}] NO REPORT" | tee -a "${LOG}"
    return 1
  fi

  # Problem path and analysis
  case "${PROBLEM}" in
    CPMCM2017C|CPMCM2017E) PROB_PATH="${PROJECT}/PMCM/${PROBLEM}" ;;
    CPMCM2014E|CPMCM2016A|CPMCM2017F|CPMCM2018F) PROB_PATH="${PROJECT}/CUMCM-CPMCM-11new/${PROBLEM}" ;;
    CUMCM2014C|CUMCM2015D|CUMCM2017B|CUMCM2017D|CUMCM2018B|CUMCM2018D|CUMCM2019C) PROB_PATH="${PROJECT}/CUMCM-CPMCM-11new/${PROBLEM}" ;;
    CUMCM2025*) PROB_PATH="${PROJECT}/CUMCM/${PROBLEM}" ;;
    CPMCM*) PROB_PATH="${PROJECT}/all_dataset/PMCM/${PROBLEM}" ;;
    *) PROB_PATH="${PROJECT}/all_dataset/CUMCM/${PROBLEM}" ;;
  esac

  local PA="${EXPDIR}/meta/problem_analysis.md"
  local RUBRIC="${EXPDIR}/scores/aggregated_refined_rubric.json"
  local MAPPING="${EXPDIR}/scores/aggregated_refined_rubric_mapping.json"
  [ ! -f "${PA}" ] && ${PYTHON} -c "import json;r=json.load(open('${RUBRIC}'));ts=[i.get('title','') for i in r];open('${PA}','w').write('#PA\n\n'+'\n'.join(f'- {t}' for t in ts))"

  ${PYTHON} -m rubric_workflow.workflow.evaluate_aggregated_report \
    --problem-id "${PROBLEM}" \
    --report "${REPORT}" \
    --problem-path "${PROB_PATH}" \
    --problem-analysis "${PA}" \
    --rubric "${RUBRIC}" \
    --rubric-mapping "${MAPPING}" \
    --output-dir "${EXPDIR}/scores/" \
    --output-stem baseline_v1 \
    --timeout 600 --temperature 0.0 --max-retries 2 \
    >> "${LOG}" 2>&1

  [ -f "${EXPDIR}/scores/baseline_v1_score.json" ] && ${PYTHON} -c "
import json
d=json.load(open('${EXPDIR}/scores/baseline_v1_score.json'))
print(f'[${PROBLEM}] Score: {d[\"raw_aggregated_score\"]:.0f}/{d[\"raw_aggregated_full_score\"]:.0f}')
" | tee -a "${LOG}"
}

TOTAL=${#QUEUE[@]}
IDX=0
while [ $IDX -lt $TOTAL ]; do
  P1="${QUEUE[$IDX]}"; IDX=$((IDX + 1))
  P2=""
  [ $IDX -lt $TOTAL ] && P2="${QUEUE[$IDX]}" && IDX=$((IDX + 1))

  echo ""; echo "=== Wave: ${P1} + ${P2:-<none>} ==="
  solve_and_score "${P1}" &
  PID1=$!
  [ -n "${P2}" ] && solve_and_score "${P2}" & PID2=$! && wait $PID1 $PID2 || wait $PID1
done

echo ""; echo "=== ALL ${TOTAL} DONE ==="
for PROBLEM in "${QUEUE[@]}"; do
  RPT="${EXPROOT}/${PROBLEM}/output/results/solution_report.md"
  if [ -f "${RPT}" ]; then
    echo "[${PROBLEM}] $(wc -l < "${RPT}") lines, $(wc -c < "${RPT}") bytes"
  else
    echo "[${PROBLEM}] NO REPORT"
  fi
done
