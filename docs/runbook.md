# MLX-JACCL Cluster Runbook

This runbook is the operational checklist for taking the Mac cluster from a
fresh terminal to a measured OpenAI-compatible LLM serving endpoint.

Use this after completing the labs, or as the starting point for a capstone
production-readiness review.

## Required Inputs

Set these values before running the hardware-backed checks:

```bash
export MODEL_DIR=/path/to/mlx/model
export HOSTFILE=hostfiles/hosts-2node.json
export RANK0_HOST=macstudio1.local
export HTTP_PORT=8080
```

## 0. Run Local Static Checks

Before using cluster hardware, run the checks that do not need MLX, SSH, RDMA,
or a real model:

```bash
./scripts/run_static_checks.sh
```

Expected:

- shell syntax checks pass
- Python syntax checks pass
- checked-in hostfiles validate
- unit tests pass
- benchmark matrix dry run writes a temporary report

For a 4-node cluster, use your local hostfile:

```bash
export HOSTFILE=hostfiles/hosts.json
```

## 1. Validate The Hostfile

```bash
python3 scripts/validate_hostfile.py "$HOSTFILE"
```

Expected:

- hostfile is valid JSON
- rank0 has a coordinator IP
- `rdma` rows match the number of hosts
- diagonal `rdma` entries are `null`

## 2. Verify SSH And RDMA

```bash
HOSTFILE="$HOSTFILE" ./scripts/verify_cluster.sh
```

Expected:

- every host responds to SSH
- every Mac shows `rdma_en*` devices

If RDMA devices are missing, stop here and fix macOS RDMA setup before running
benchmarks.

## 3. Verify Model Sync

```bash
MODEL_DIR="$MODEL_DIR" HOSTFILE="$HOSTFILE" ./scripts/verify_model_sync.sh
```

Expected:

- every host prints `OK`
- exit code is `0`

If any host prints `MISSING`, sync the model to the same absolute path on that
host.

## 4. Run Benchmark Matrix

```bash
MODEL_DIR="$MODEL_DIR" ./scripts/run_benchmark_matrix.sh
```

Expected:

- available hostfiles produce result rows
- missing hostfiles are skipped
- report includes `world_size`, generated tokens, seconds, and tokens/sec

Copy the result into `docs/benchmark-template.md` or a class worksheet.

## 5. Start The Server

```bash
MODEL_DIR="$MODEL_DIR" HOSTFILE="$HOSTFILE" ./scripts/run_openai_cluster_server.sh
```

Useful runtime knobs:

```bash
QUEUE_MAX=2
REQ_TIMEOUT=120
WORKER_TIMEOUT=120
HTTP_PORT=8080
CTRL_PORT=18080
```

Expected startup logs:

```text
[rank0] control-plane listening on 0.0.0.0:18080
[worker 1] connected to control-plane ...
[rank0] all workers connected
```

## 6. Check Health And Model Discovery

```bash
curl -s "http://$RANK0_HOST:$HTTP_PORT/health"
curl -s "http://$RANK0_HOST:$HTTP_PORT/v1/models"
curl -s "http://$RANK0_HOST:$HTTP_PORT/queue"
```

Expected:

- `/health` has `status: ok`
- `missing_worker_ranks` is empty
- `/v1/models` reports the expected model id
- `/queue` reports queue size and max

## 7. Run API Smoke Tests

Use the wrapper for the standard endpoint checks:

```bash
RANK0_HOST="$RANK0_HOST" HTTP_PORT="$HTTP_PORT" ./scripts/run_api_smoke.sh
```

To include streaming in the wrapper:

```bash
CHECK_STREAMING=1 RANK0_HOST="$RANK0_HOST" HTTP_PORT="$HTTP_PORT" ./scripts/run_api_smoke.sh
```

The individual commands are below when students need to inspect one endpoint.

Chat:

```bash
curl -s "http://$RANK0_HOST:$HTTP_PORT/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"hello"}],"max_tokens":16}'
```

Text completion:

```bash
curl -s "http://$RANK0_HOST:$HTTP_PORT/v1/completions" \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"Explain RDMA in one sentence.","max_tokens":32}'
```

Streaming:

```bash
python3 scripts/test_streaming.py \
  --url "http://$RANK0_HOST:$HTTP_PORT" \
  --prompt "Explain JACCL in one sentence." \
  --max-tokens 64
```

## 8. Run Load Test

```bash
python3 scripts/load_test_openai_api.py \
  --url "http://$RANK0_HOST:$HTTP_PORT" \
  --concurrency 2 \
  --requests 10 \
  --max-tokens 128 \
  --json-out /tmp/mlx-jaccl-load-summary.json
```

Expected:

- summary includes success count, error count, p50, p95, and status counts
- server logs include `cluster_request` JSON records

## 9. Failure Drill

Start with shorter timeouts:

```bash
WORKER_TIMEOUT=10 REQ_TIMEOUT=20 \
MODEL_DIR="$MODEL_DIR" \
HOSTFILE="$HOSTFILE" \
./scripts/run_openai_cluster_server.sh
```

During a long request, kill one worker:

```bash
ssh macstudio2.local 'pkill -f openai_cluster_server.py || true'
```

Expected:

- client gets a bounded error
- `/health` reports `status: degraded`
- `missing_worker_ranks` includes the killed rank

Restart after a failure drill before trusting benchmark numbers again.

## 10. Stop The Cluster

```bash
HOSTFILE="$HOSTFILE" ./scripts/stop_openai_cluster_server.sh
```

Expected:

- server processes are stopped on every configured host

## Troubleshooting

### Curl Hangs

Likely causes:

- a worker rank missed `generate()`
- worker control-plane socket disconnected
- model path differs across hosts
- RDMA topology does not match the hostfile

Run:

```bash
curl -s "http://$RANK0_HOST:$HTTP_PORT/health"
HOSTFILE="$HOSTFILE" ./scripts/verify_cluster.sh
MODEL_DIR="$MODEL_DIR" HOSTFILE="$HOSTFILE" ./scripts/verify_model_sync.sh
```

### Server Starts But Workers Do Not Connect

Check:

- `CTRL_HOST` is reachable from worker Macs
- `CTRL_PORT` is not blocked
- rank0 `ips` in the hostfile points to the LAN address, not an RDMA interface

### Benchmark Results Are Worse With More Nodes

Check:

- model fits the tested sharding pattern
- Thunderbolt cabling matches the hostfile
- RDMA devices are enabled
- prompt and output token settings are identical across runs
- no stale server processes are running

## Minimum Capstone Evidence

Students should save:

- validated hostfile
- `verify_cluster.sh` output
- `verify_model_sync.sh` output
- benchmark matrix report
- `/health` output
- one chat completion response
- one streaming validation result
- one load test JSON summary
- one paragraph explaining the observed bottleneck

Use `docs/student-progress.md` as the worksheet for collecting this evidence.
