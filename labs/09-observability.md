# Lab 09: Cluster Observability

In this lab, students collect structured request logs from the rank0 server and
use them to understand queueing, generation time, token counts, worker
connectivity, and failures.

The repo already returns timing in non-streaming API responses. This lab adds
server-side JSON logs so operators can debug slow or failed requests even when
the client only reports a timeout.

## Learning Goals

- Read structured JSON logs emitted by rank0.
- Distinguish queue wait time from generation time.
- Compare API request throughput with benchmark throughput.
- Use log fields to debug worker failures and backpressure.

## Repo Files

- `server/observability.py`
- `server/openai_cluster_server.py`
- `tests/test_observability.py`
- `scripts/load_test_openai_api.py`
- `docs/runtime-tests.md`

## Hardware Needed

| Path | Hardware |
| --- | --- |
| Observability helper tests | Local checkout only |
| Request log runtime test | One or more Macs with a running server |
| Cluster log runtime test | Two or more Macs, SSH, RDMA, synced `MODEL_DIR` |

## Step 1: Run Local Observability Tests

```bash
python3 -m unittest tests/test_observability.py
```

Expected:

- success records include token totals and tokens/sec
- error records include the error string
- durations are rounded consistently

## Step 2: Start The Server

```bash
MODEL_DIR="$MODEL_DIR" HOSTFILE=hostfiles/hosts-2node.json ./scripts/run_openai_cluster_server.sh
```

Keep the terminal visible because structured logs are printed to stdout.

## Step 3: Send A Request

```bash
curl -s "http://$RANK0_HOST:8080/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"hello"}],"max_tokens":32}'
```

Expected log fields:

- `event`
- `created`
- `request_id`
- `model`
- `kind`
- `stream`
- `status`
- `world_size`
- `connected_workers`
- `queue_wait_seconds`
- `generation_seconds`
- `prompt_tokens`
- `completion_tokens`
- `total_tokens`
- `tokens_per_sec`

Example:

```json
{"completion_tokens":12,"connected_workers":1,"event":"cluster_request","generation_seconds":1.234,"kind":"chat","model":"Qwen3-4B","prompt_tokens":9,"queue_wait_seconds":0.001,"request_id":"chatcmpl-...","status":"ok","stream":false,"tokens_per_sec":9.724,"total_tokens":21,"world_size":2}
```

## Step 4: Compare With Load Test Output

```bash
python3 scripts/load_test_openai_api.py \
  --url "http://$RANK0_HOST:8080" \
  --concurrency 2 \
  --requests 4 \
  --max-tokens 128
```

Expected:

- load tester reports p50 and p95 latency
- server logs show queue wait and generation time per request
- students can explain whether latency came from queueing or generation

## Step 5: Observe An Error Log

Use Lab 07 to kill a worker during a request.

Expected:

- request log has `status: error`
- `error` explains missing, disconnected, or timed-out worker ranks
- `/health` reports degraded worker state

## Runtime Test Record

Use this format when recording cluster results:

```markdown
## Runtime Test Result

- Lab: LAB-09 Cluster Observability
- Test id: RT-09.1
- Date:
- Operator:
- Model:
- Hostfile:
- World size:
- Mac hardware:
- Command: curl -s "http://$RANK0_HOST:8080/v1/chat/completions" ...
- Expected: one JSON cluster_request log with token and timing fields
- Actual:
- Result: PASS | FAIL | BLOCKED
- Notes:
```

## Completion Checklist

- `python3 -m unittest tests/test_observability.py` passes.
- A successful request emits one `cluster_request` JSON log.
- Log includes queue wait, generation time, token counts, and tokens/sec.
- Load test latency can be compared with server-side timing.
- Failure injection emits an error log.
- Runtime test results are recorded using the template above.
