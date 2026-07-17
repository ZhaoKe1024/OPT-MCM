#!/usr/bin/env bash

set -Eeuo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

export PYTHONIOENCODING="${PYTHONIOENCODING:-utf-8}"

PYTHON_BIN="${PYTHON_BIN:-python}"
exec "$PYTHON_BIN" -m rubric_workflow.workflow.parallel_evolve_launcher "$@"
