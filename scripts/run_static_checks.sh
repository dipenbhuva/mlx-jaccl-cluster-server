#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# Run Local Static Checks
# =============================================================================
# Runs all checks that do not require MLX hardware, SSH, RDMA, or a real model.
# This is the default pre-PR check for lab and helper-script changes.
# =============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"

cd "$REPO_DIR"

echo "== Shell syntax =="
bash -n scripts/run_openai_cluster_server.sh
bash -n scripts/stop_openai_cluster_server.sh
bash -n scripts/verify_cluster.sh
bash -n scripts/verify_model_sync.sh
bash -n scripts/run_benchmark_matrix.sh
bash -n scripts/run_static_checks.sh
if [[ -f scripts/run_api_smoke.sh ]]; then
  bash -n scripts/run_api_smoke.sh
fi

echo
echo "== Python syntax =="
python3 -m py_compile \
  server/openai_cluster_server.py \
  server/health_status.py \
  server/worker_control.py \
  server/observability.py \
  scripts/jaccl_tps_bench.py \
  scripts/load_test_openai_api.py \
  scripts/test_streaming.py \
  scripts/validate_hostfile.py

echo
echo "== Hostfile validation =="
python3 scripts/validate_hostfile.py \
  hostfiles/hosts-1node.json \
  hostfiles/hosts-2node.json \
  hostfiles/hosts.json.example

echo
echo "== Unit tests =="
python3 -m unittest discover -s tests

if python3 -c "import pytest" >/dev/null 2>&1; then
  echo
  echo "== Pytest =="
  python3 -m pytest
else
  echo
  echo "== Pytest =="
  echo "pytest not installed; skipped optional pytest run"
fi

echo
echo "== Benchmark matrix dry run =="
tmp_report="$(mktemp -t mlx-jaccl-benchmark.XXXXXX.md)"
trap 'rm -f "$tmp_report"' EXIT
DRY_RUN=1 MODEL_DIR=/path/to/model RESULT_FILE="$tmp_report" ./scripts/run_benchmark_matrix.sh

echo
echo "All local static checks passed."
