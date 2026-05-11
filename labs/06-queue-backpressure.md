# Lab 06: Queue Backpressure

In this lab, students put concurrent traffic through the rank0 HTTP API and
observe how the server rejects excess work when the request queue is full.

The current server processes generation requests sequentially because every
request needs all distributed ranks to enter `generate()`. `QUEUE_MAX` is the
admission-control knob that prevents unlimited requests from piling up.

## Learning Goals

- Generate concurrent API traffic against rank0.
- Observe successful requests and `429` queue-full responses.
- Measure p50 and p95 latency for the tested workload.
- Understand why queueing is part of production LLM serving.

## Repo Files

- `scripts/load_test_openai_api.py`
- `tests/test_load_test_stats.py`
- `server/openai_cluster_server.py`
- `docs/runtime-tests.md`

## Hardware Needed

| Path | Hardware |
| --- | --- |
| Load test stats tests | Local checkout only |
| Backpressure runtime test | One or more Macs with a running server |
| Distributed backpressure runtime test | Two or more Macs, SSH, RDMA, synced `MODEL_DIR` |

## Step 1: Run Local Stats Tests

```bash
python3 -m unittest tests/test_load_test_stats.py
```

Expected:

- percentile calculations work
- status counts include `429`
- invalid arguments are rejected

## Step 2: Start The Server With A Tiny Queue

Use `QUEUE_MAX=1` to make backpressure easy to see.

```bash
QUEUE_MAX=1 MODEL_DIR="$MODEL_DIR" HOSTFILE=hostfiles/hosts-2node.json ./scripts/run_openai_cluster_server.sh
```

For a single-node smoke test:

```bash
QUEUE_MAX=1 MODEL_DIR="$MODEL_DIR" HOSTFILE=hostfiles/hosts-1node.json ./scripts/run_openai_cluster_server.sh
```

## Step 3: Run Concurrent Chat Traffic

```bash
python3 scripts/load_test_openai_api.py \
  --url "http://$RANK0_HOST:8080" \
  --concurrency 4 \
  --requests 8 \
  --max-tokens 128
```

Expected:

- at least one request succeeds
- with `QUEUE_MAX=1`, at least one request should return `429` under enough concurrency
- summary prints `success_count`, `error_count`, `count_429`, p50 latency, and p95 latency

## Step 4: Check Queue State During Load

While the load test is running:

```bash
curl -s "http://$RANK0_HOST:8080/queue"
```

Expected:

- `size` changes while requests are queued
- `size` does not exceed `max`

## Step 5: Save JSON Summary

```bash
python3 scripts/load_test_openai_api.py \
  --url "http://$RANK0_HOST:8080" \
  --concurrency 4 \
  --requests 8 \
  --max-tokens 128 \
  --json-out /tmp/mlx-jaccl-load-summary.json
```

Expected:

- JSON summary contains request counts, status counts, `count_429`, p50, and p95

## Runtime Test Record

Use this format when recording cluster results:

```markdown
## Runtime Test Result

- Lab: LAB-06 Queue Backpressure
- Test id: RT-06.1
- Date:
- Operator:
- Model:
- Hostfile:
- World size:
- Mac hardware:
- Command: python3 scripts/load_test_openai_api.py --url "http://$RANK0_HOST:8080" --concurrency 4 --requests 8 --max-tokens 128
- Expected: successful responses plus at least one 429 when QUEUE_MAX=1
- Actual:
- Result: PASS | FAIL | BLOCKED
- Notes:
```

## Completion Checklist

- `python3 -m unittest tests/test_load_test_stats.py` passes.
- Server starts with `QUEUE_MAX=1`.
- Load test reports success count and `429` count.
- `/queue` remains bounded by `QUEUE_MAX`.
- Student can explain why queue rejection is safer than unlimited pending work.
- Runtime test results are recorded using the template above.
