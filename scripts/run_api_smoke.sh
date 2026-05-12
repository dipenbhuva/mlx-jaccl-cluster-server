#!/usr/bin/env bash
set -euo pipefail

# =============================================================================
# Run Rank0 API Smoke Checks
# =============================================================================
# Targets an already-running OpenAI-compatible server on rank0.
#
# Optional:
#   RANK0_HOST        Rank0 HTTP host (default: localhost)
#   HTTP_PORT         Rank0 HTTP port (default: 8080)
#   MODEL_ID          Model id to include in valid requests (default: omitted)
#   PROMPT            Prompt for smoke requests
#   MAX_TOKENS        Max tokens for smoke requests (default: 16)
#   CHECK_STREAMING   Set to 1 to run scripts/test_streaming.py (default: 0)
#
# Example:
#   RANK0_HOST=macstudio1.local HTTP_PORT=8080 ./scripts/run_api_smoke.sh
# =============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(dirname "$SCRIPT_DIR")"

RANK0_HOST="${RANK0_HOST:-localhost}"
HTTP_PORT="${HTTP_PORT:-8080}"
BASE_URL="http://$RANK0_HOST:$HTTP_PORT"
PROMPT="${PROMPT:-hello}"
MAX_TOKENS="${MAX_TOKENS:-16}"
CHECK_STREAMING="${CHECK_STREAMING:-0}"

tmpdir="$(mktemp -d)"
trap 'rm -rf "$tmpdir"' EXIT

json_quote() {
  python3 - "$1" <<'PY'
import json
import sys

print(json.dumps(sys.argv[1]))
PY
}

json_model_field=""
if [[ -n "${MODEL_ID:-}" ]]; then
  model_json="$(json_quote "$MODEL_ID")"
  json_model_field="\"model\":$model_json,"
fi
prompt_json="$(json_quote "$PROMPT")"

require_status() {
  local name="$1"
  local expected="$2"
  local method="$3"
  local path="$4"
  local data="${5:-}"
  local body="$tmpdir/$name.body"
  local status

  if [[ "$method" == "GET" ]]; then
    status="$(curl -sS -o "$body" -w '%{http_code}' "$BASE_URL$path")"
  else
    status="$(curl -sS -o "$body" -w '%{http_code}' "$BASE_URL$path" \
      -H 'Content-Type: application/json' \
      -d "$data")"
  fi

  if [[ "$status" != "$expected" ]]; then
    echo "FAIL $name: expected HTTP $expected, got $status"
    echo "Response body:"
    cat "$body"
    echo
    exit 1
  fi

  echo "OK $name: HTTP $status"
}

echo "Running API smoke checks against $BASE_URL"

require_status "health" "200" "GET" "/health"
require_status "models" "200" "GET" "/v1/models"
require_status "queue" "200" "GET" "/queue"

chat_payload="{${json_model_field}\"messages\":[{\"role\":\"user\",\"content\":$prompt_json}],\"max_tokens\":$MAX_TOKENS}"
completion_payload="{${json_model_field}\"prompt\":$prompt_json,\"max_tokens\":$MAX_TOKENS}"

require_status "chat_completion" "200" "POST" "/v1/chat/completions" "$chat_payload"
require_status "text_completion" "200" "POST" "/v1/completions" "$completion_payload"

require_status "wrong_model_rejected" "400" "POST" "/v1/chat/completions" \
  '{"model":"wrong-model","messages":[{"role":"user","content":"hello"}],"max_tokens":16}'

require_status "multi_prompt_rejected" "400" "POST" "/v1/completions" \
  '{"prompt":["one","two"],"max_tokens":16}'

if [[ "$CHECK_STREAMING" == "1" ]]; then
  python3 "$REPO_DIR/scripts/test_streaming.py" \
    --url "$BASE_URL" \
    --prompt "$PROMPT" \
    --max-tokens "$MAX_TOKENS"
fi

echo "API smoke checks passed."
