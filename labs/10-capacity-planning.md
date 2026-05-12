# Lab 10: Capacity Planning

In this lab, students answer the practical production question for this repo:
how many users can this Mac MLX/JACCL cluster serve for a specific model,
prompt shape, and latency target?

The answer depends on measured throughput, queueing, worker health, model size,
prompt length, output length, and acceptable latency. Students should leave
with a small capacity report, not just a tokens/sec number.

## Learning Goals

- Combine benchmark data and API load-test data.
- Find the concurrency level where latency or errors become unacceptable.
- Recommend `QUEUE_MAX`, `REQ_TIMEOUT`, and `WORKER_TIMEOUT` for a tested model.
- Produce a concise capacity report for the cluster.

## Repo Files

- `docs/runbook.md`
- `docs/benchmark-template.md`
- `scripts/run_benchmark_matrix.sh`
- `scripts/load_test_openai_api.py`
- `scripts/verify_cluster.sh`
- `scripts/verify_model_sync.sh`
- `docs/runtime-tests.md`

## Hardware Needed

| Path | Hardware |
| --- | --- |
| Dry-run preparation | Local checkout only |
| 1-node capacity exercise | One Mac with local MLX model |
| 2-node capacity exercise | Two Macs, SSH, RDMA, synced `MODEL_DIR` |
| 4-node capacity exercise | Four Macs, full Thunderbolt mesh, synced `MODEL_DIR` |

## Step 1: Run The Readiness Checklist

Follow `docs/runbook.md` through:

- hostfile validation
- SSH/RDMA verification
- model sync verification
- benchmark matrix
- server startup
- health check
- API smoke test

Do not run load tests until these pass.

## Step 2: Record The Baseline Benchmark

```bash
MODEL_DIR="$MODEL_DIR" ./scripts/run_benchmark_matrix.sh
```

Record:

- model name
- world size
- prompt tokens
- generated tokens
- seconds
- tokens/sec

Use `docs/benchmark-template.md` to keep results consistent.

## Step 3: Pick A Latency Target

Choose a target before load testing.

Examples:

- interactive demo: p95 under 20 seconds
- classroom exercise: p95 under 60 seconds
- batch-style usage: p95 under 180 seconds

Write down the target in the report.

## Step 4: Run API Capacity Tests

Start with concurrency 1:

```bash
python3 scripts/load_test_openai_api.py \
  --url "http://$RANK0_HOST:$HTTP_PORT" \
  --concurrency 1 \
  --requests 5 \
  --max-tokens 128 \
  --json-out /tmp/capacity-c1.json
```

Then test concurrency 2:

```bash
python3 scripts/load_test_openai_api.py \
  --url "http://$RANK0_HOST:$HTTP_PORT" \
  --concurrency 2 \
  --requests 10 \
  --max-tokens 128 \
  --json-out /tmp/capacity-c2.json
```

Then test concurrency 4:

```bash
python3 scripts/load_test_openai_api.py \
  --url "http://$RANK0_HOST:$HTTP_PORT" \
  --concurrency 4 \
  --requests 20 \
  --max-tokens 128 \
  --json-out /tmp/capacity-c4.json
```

Stop when:

- p95 exceeds the target
- `429` responses are common
- worker failures appear
- the cluster becomes operationally unstable

## Step 5: Compare Queue Settings

Repeat one load test with a smaller queue:

```bash
QUEUE_MAX=1 MODEL_DIR="$MODEL_DIR" HOSTFILE="$HOSTFILE" ./scripts/run_openai_cluster_server.sh
```

Then:

```bash
python3 scripts/load_test_openai_api.py \
  --url "http://$RANK0_HOST:$HTTP_PORT" \
  --concurrency 4 \
  --requests 20 \
  --max-tokens 128
```

Compare:

- latency
- `429` count
- user experience
- server stability

## Step 6: Write The Capacity Report

Use this structure:

```markdown
# Capacity Report

- Model:
- Model path:
- Mac hardware:
- Hostfile:
- World size:
- Prompt:
- Max output tokens:
- Latency target:
- Recommended QUEUE_MAX:
- Recommended REQ_TIMEOUT:
- Recommended WORKER_TIMEOUT:

## Benchmark

| World size | Prompt tokens | Generated tokens | Seconds | Tokens/sec |
| ---: | ---: | ---: | ---: | ---: |
|  |  |  |  |  |

## API Load

| Concurrency | Requests | Success | 429 | Errors | p50 sec | p95 sec |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |
| 4 |  |  |  |  |  |  |

## Conclusion

- Maximum recommended concurrency:
- First bottleneck observed:
- Operational risk:
- Next experiment:
```

## Runtime Test Record

Use this format when recording cluster results:

```markdown
## Runtime Test Result

- Lab: LAB-10 Capacity Planning
- Test id: RT-10.2
- Date:
- Operator:
- Model:
- Hostfile:
- World size:
- Mac hardware:
- Command: python3 scripts/load_test_openai_api.py ...
- Expected: identify first concurrency level where latency or errors become unacceptable
- Actual:
- Result: PASS | FAIL | BLOCKED
- Notes:
```

## Completion Checklist

- `docs/runbook.md` readiness checks are complete.
- Benchmark matrix result is recorded.
- At least two API concurrency levels are tested.
- p50 and p95 latency are recorded.
- `429` and other errors are recorded.
- Recommended `QUEUE_MAX`, `REQ_TIMEOUT`, and `WORKER_TIMEOUT` are written down.
- Student explains the observed bottleneck.
- Runtime test results are recorded using the template above.
