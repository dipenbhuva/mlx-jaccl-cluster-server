#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# Verify MLX Model Directory Sync Across Cluster Hosts
# =============================================================================
# Checks that MODEL_DIR exists at the same path on every configured host.
#
# Required:
#   MODEL_DIR  Path to the MLX model directory
#
# Optional:
#   HOSTFILE             Path to hostfile (default: hostfiles/hosts.json)
#   HOSTS                Space-separated list of hosts (overrides hostfile)
#   SSH_CONNECT_TIMEOUT  SSH connect timeout in seconds (default: 5)
#
# Example:
#   MODEL_DIR=/path/to/model ./scripts/verify_model_sync.sh
#   MODEL_DIR=/path/to/model HOSTFILE=hostfiles/hosts-2node.json ./scripts/verify_model_sync.sh
# =============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"

if [[ -z "${MODEL_DIR:-}" ]]; then
  echo "ERROR: MODEL_DIR is required. Set it to the path of your MLX model."
  echo "Example: MODEL_DIR=/path/to/model ./scripts/verify_model_sync.sh"
  exit 1
fi

if [[ ! -d "$MODEL_DIR" ]]; then
  echo "ERROR: MODEL_DIR does not exist on this machine: $MODEL_DIR"
  exit 1
fi

SSH_CONNECT_TIMEOUT="${SSH_CONNECT_TIMEOUT:-5}"

if [[ -z "${HOSTS:-}" ]]; then
  HOSTFILE="${HOSTFILE:-$REPO_DIR/hostfiles/hosts.json}"

  if [[ ! -f "$HOSTFILE" ]]; then
    echo "ERROR: Hostfile not found: $HOSTFILE"
    echo "Create a hostfile or set HOSTFILE=/path/to/your/hostfile.json"
    exit 1
  fi

  if [[ -x "$REPO_DIR/scripts/validate_hostfile.py" ]]; then
    if ! validation_output="$(python3 "$REPO_DIR/scripts/validate_hostfile.py" "$HOSTFILE" 2>&1)"; then
      echo "$validation_output"
      exit 1
    fi
  fi

  HOSTS=$(python3 - "$HOSTFILE" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as f:
    hosts = json.load(f)

print(" ".join(h["ssh"] for h in hosts))
PY
  )
fi

if [[ -z "$HOSTS" ]]; then
  echo "ERROR: No hosts found. Set HOSTS or create a hostfile."
  exit 1
fi

REMOTE_MODEL_DIR="$(printf '%q' "$MODEL_DIR")"

echo "Verifying MODEL_DIR on cluster hosts"
echo "Model: $MODEL_DIR"
echo "Hosts: $HOSTS"
echo

status=0
for h in $HOSTS; do
  printf "### %s: " "$h"
  if ssh -o ConnectTimeout="$SSH_CONNECT_TIMEOUT" "$h" "test -d $REMOTE_MODEL_DIR" 2>/dev/null; then
    echo "OK"
  else
    echo "MISSING"
    status=1
  fi
done

exit "$status"
