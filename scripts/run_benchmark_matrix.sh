#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# Run MLX-JACCL Benchmark Matrix
# =============================================================================
# Runs scripts/jaccl_tps_bench.py across available hostfiles and writes a
# timestamped benchmark report.
#
# Required:
#   MODEL_DIR  Path to the MLX model directory
#
# Optional:
#   HOSTFILES   Space-separated hostfiles to test
#   ENV_NAME    Conda environment name (default: mlxjccl)
#   PROMPT      Benchmark prompt
#   MAX_TOKENS  Generated token target (default: 128)
#   OUTPUT_DIR  Benchmark output directory (default: benchmarks)
#   RESULT_FILE Exact result path to write
#   DRY_RUN     Set to 1 to print commands without running mlx.launch
#
# Example:
#   MODEL_DIR=/path/to/model ./scripts/run_benchmark_matrix.sh
#   MODEL_DIR=/path/to/model HOSTFILES="hostfiles/hosts-1node.json hostfiles/hosts-2node.json" ./scripts/run_benchmark_matrix.sh
# =============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"

if [[ -z "${MODEL_DIR:-}" ]]; then
  echo "ERROR: MODEL_DIR is required. Set it to the path of your MLX model."
  echo "Example: MODEL_DIR=/path/to/model ./scripts/run_benchmark_matrix.sh"
  exit 1
fi

DRY_RUN="${DRY_RUN:-0}"
if [[ "$DRY_RUN" != "1" && ! -d "$MODEL_DIR" ]]; then
  echo "ERROR: MODEL_DIR does not exist on this machine: $MODEL_DIR"
  exit 1
fi

ENV_NAME="${ENV_NAME:-mlxjccl}"
PROMPT="${PROMPT:-Explain Thunderbolt RDMA in two sentences.}"
MAX_TOKENS="${MAX_TOKENS:-128}"
OUTPUT_DIR="${OUTPUT_DIR:-$REPO_DIR/benchmarks}"
HOSTFILES="${HOSTFILES:-$REPO_DIR/hostfiles/hosts-1node.json $REPO_DIR/hostfiles/hosts-2node.json $REPO_DIR/hostfiles/hosts.json}"

RUN_ID="$(date +%Y%m%d-%H%M%S)"
RESULT_FILE="${RESULT_FILE:-$OUTPUT_DIR/benchmark-$RUN_ID.md}"

mkdir -p "$(dirname "$RESULT_FILE")"

{
  echo "# MLX-JACCL Benchmark Matrix"
  echo
  echo "- Date: $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
  echo "- Model: $MODEL_DIR"
  echo "- Prompt: $PROMPT"
  echo "- Max tokens: $MAX_TOKENS"
  echo "- Dry run: $DRY_RUN"
  echo
  echo "| Hostfile | World size | Status | Prompt tokens | Generated tokens | Seconds | Tokens/sec |"
  echo "| --- | ---: | --- | ---: | ---: | ---: | ---: |"
} >"$RESULT_FILE"

overall_status=0

for hostfile in $HOSTFILES; do
  if [[ ! -f "$hostfile" ]]; then
    echo "Skipping missing hostfile: $hostfile"
    echo "| \`$hostfile\` | - | skipped | - | - | - | - |" >>"$RESULT_FILE"
    continue
  fi

  if [[ -x "$REPO_DIR/scripts/validate_hostfile.py" ]]; then
    if ! validation_output="$(python3 "$REPO_DIR/scripts/validate_hostfile.py" "$hostfile" 2>&1)"; then
      echo "$validation_output"
      echo "| \`$hostfile\` | - | invalid hostfile | - | - | - | - |" >>"$RESULT_FILE"
      overall_status=1
      continue
    fi
  fi

  world_size="$(python3 - "$hostfile" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as f:
    print(len(json.load(f)))
PY
  )"

  cmd=(
    conda run -n "$ENV_NAME" mlx.launch --verbose --backend jaccl
    --hostfile "$hostfile"
    --env MLX_METAL_FAST_SYNCH=1
    --env HF_HUB_OFFLINE=1
    --env TRANSFORMERS_OFFLINE=1
    --
    python "$REPO_DIR/scripts/jaccl_tps_bench.py"
    --model "$MODEL_DIR"
    --prompt "$PROMPT"
    --max-tokens "$MAX_TOKENS"
  )

  echo "Running benchmark: $hostfile (world_size=$world_size)"
  quoted_cmd="$(printf '%q ' "${cmd[@]}")"

  {
    echo
    echo "## $hostfile"
    echo
    echo '```bash'
    echo "$quoted_cmd"
    echo '```'
    echo
  } >>"$RESULT_FILE"

  if [[ "$DRY_RUN" == "1" ]]; then
    echo "| \`$hostfile\` | $world_size | dry-run | - | - | - | - |" >>"$RESULT_FILE"
    continue
  fi

  set +e
  output="$("${cmd[@]}" 2>&1)"
  status=$?
  set -e

  {
    echo '```text'
    echo "$output"
    echo '```'
    echo
  } >>"$RESULT_FILE"

  if [[ "$status" -ne 0 ]]; then
    echo "| \`$hostfile\` | $world_size | failed | - | - | - | - |" >>"$RESULT_FILE"
    overall_status=1
    continue
  fi

  prompt_tokens="$(awk -F= '/^prompt_tokens=/{print $2}' <<<"$output" | tail -n 1)"
  gen_tokens="$(awk -F= '/^gen_tokens=/{print $2}' <<<"$output" | tail -n 1)"
  seconds="$(awk -F= '/^seconds=/{print $2}' <<<"$output" | tail -n 1)"
  tokens_per_sec="$(awk -F= '/^tokens_per_sec=/{print $2}' <<<"$output" | tail -n 1)"

  echo "| \`$hostfile\` | $world_size | ok | ${prompt_tokens:-?} | ${gen_tokens:-?} | ${seconds:-?} | ${tokens_per_sec:-?} |" >>"$RESULT_FILE"
done

echo
echo "Benchmark report: $RESULT_FILE"
exit "$overall_status"
