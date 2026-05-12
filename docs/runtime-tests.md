# Runtime Test Matrix

This document defines the runtime tests that should be created or executed for
each AI Accelerator lab. The tests are specific to this repository's Mac
cluster serving path:

```text
hostfile -> mlx.launch --backend jaccl -> all ranks load MODEL_DIR
  -> rank0 FastAPI server -> TCP control plane -> worker generate()
```

Every lab PR should update this file with the tests it adds, the exact command
to run, and the expected result. Tests that require physical Mac nodes should
stay explicit instead of being hidden behind unit tests.

## Test Tiers

| Tier | Name | Requires | Used for |
| --- | --- | --- | --- |
| T0 | Static | Local checkout only | Shell syntax, Python syntax, hostfile validation |
| T1 | Local single-rank | One Mac, local MLX model | Basic model load, 1-node benchmark, API smoke test |
| T2 | Two-node cluster | Two Macs, SSH, RDMA, shared `MODEL_DIR` path | Worker control plane, queueing, streaming, failure injection |
| T4 | Four-node cluster | Four Macs, full Thunderbolt mesh, SSH, RDMA | Topology validation, scaling, capacity planning |

## Common Environment

Set these before hardware-backed runtime tests:

```bash
export MODEL_DIR=/path/to/mlx/model
export HOSTFILE=hostfiles/hosts-2node.json
export RANK0_HOST=macstudio1.local
export HTTP_PORT=8080
```

For 4-node tests, use the real local hostfile:

```bash
export HOSTFILE=hostfiles/hosts.json
```

## Common Static Checks

These should pass before any hardware-backed lab run:

```bash
./scripts/run_static_checks.sh
```

The static check wrapper includes shell syntax checks, Python syntax checks,
hostfile validation, unit tests, optional pytest, and a benchmark-matrix dry
run. If you need to run the pieces manually, use:

```bash
bash -n scripts/run_openai_cluster_server.sh
bash -n scripts/stop_openai_cluster_server.sh
bash -n scripts/verify_cluster.sh
bash -n scripts/verify_model_sync.sh
bash -n scripts/run_benchmark_matrix.sh
bash -n scripts/run_static_checks.sh
bash -n scripts/run_api_smoke.sh
python3 -m py_compile server/openai_cluster_server.py server/health_status.py server/worker_control.py server/observability.py scripts/jaccl_tps_bench.py scripts/load_test_openai_api.py scripts/test_streaming.py scripts/validate_hostfile.py
python3 scripts/validate_hostfile.py hostfiles/hosts-1node.json
python3 scripts/validate_hostfile.py hostfiles/hosts-2node.json
python3 scripts/validate_hostfile.py hostfiles/hosts.json.example
python3 -m unittest discover -s tests
```

## Runtime Test Record Template

Use this template in PR descriptions and lab result files.

```markdown
## Runtime Test Result

- Lab:
- Test id:
- Date:
- Operator:
- Model:
- Hostfile:
- World size:
- Mac hardware:
- Command:
- Expected:
- Actual:
- Result: PASS | FAIL | BLOCKED
- Notes:
```

## LAB-01 Runtime Tests: Hostfile And RDMA Topology

### RT-01.1: Validate Checked-In Hostfiles

Tier: T0

Command:

```bash
python3 scripts/validate_hostfile.py hostfiles/hosts-1node.json
python3 scripts/validate_hostfile.py hostfiles/hosts-2node.json
python3 scripts/validate_hostfile.py hostfiles/hosts.json.example
```

Expected:

- All checked-in hostfiles pass validation.
- Output clearly names the hostfile being validated.
- Exit code is `0`.

### RT-01.2: Reject Broken Hostfiles

Tier: T0

Command:

```bash
python3 -m unittest tests/test_validate_hostfile.py

# Optional when pytest is installed:
python3 -m pytest tests/test_validate_hostfile.py
```

Expected:

- Invalid JSON fails.
- Missing `ssh` fails.
- Rank0 with empty `ips` fails.
- `rdma` row length mismatch fails.
- Non-null diagonal `rdma` entry fails.

### RT-01.3: Verify Real Cluster Connectivity

Tier: T2 or T4

Command:

```bash
HOSTFILE="$HOSTFILE" ./scripts/verify_cluster.sh
```

Expected:

- SSH check prints each configured host.
- RDMA check shows `rdma_en*` devices on each Mac.
- Missing RDMA devices are visible in the output and treated as a setup issue.

## LAB-02 Runtime Tests: Model Sync Across Nodes

### RT-02.1: Verify Model Path Exists Everywhere

Tier: T2 or T4

Command:

```bash
MODEL_DIR="$MODEL_DIR" HOSTFILE="$HOSTFILE" ./scripts/verify_model_sync.sh
```

Expected:

- Every host prints `OK`.
- Exit code is `0`.

### RT-02.2: Detect Missing Local Model Path

Tier: T2 or T4

Command:

```bash
MODEL_DIR=/path/that/does/not/exist HOSTFILE="$HOSTFILE" ./scripts/verify_model_sync.sh
```

Expected:

- Exit code is nonzero.
- Output says `MODEL_DIR` does not exist on this machine.

### RT-02.3: Detect Missing Remote Model Path

Tier: T2 or T4

Command:

```bash
TMP_MODEL_DIR="$(mktemp -d)"
MODEL_DIR="$TMP_MODEL_DIR" HOSTFILE="$HOSTFILE" ./scripts/verify_model_sync.sh
```

Expected:

- Rank0 may print `OK` if it is the local launcher.
- Any worker that does not have the temporary path prints `MISSING`.
- Exit code is nonzero.
- Output tells the student which host is not ready.

## LAB-03 Runtime Tests: Benchmark Scaling

### RT-03.1: Single Host Benchmark

Tier: T1

Command:

```bash
conda run -n mlxjccl mlx.launch --verbose --backend jaccl \
  --hostfile hostfiles/hosts-1node.json \
  --env MLX_METAL_FAST_SYNCH=1 \
  --env HF_HUB_OFFLINE=1 \
  --env TRANSFORMERS_OFFLINE=1 -- \
  python scripts/jaccl_tps_bench.py \
  --model "$MODEL_DIR" \
  --prompt "Explain Thunderbolt RDMA in two sentences." \
  --max-tokens 128
```

Expected:

- Rank0 prints `world_size=1`.
- Rank0 prints `tokens_per_sec`.
- No HuggingFace download is attempted.

### RT-03.2: Two Host Benchmark

Tier: T2

Command:

```bash
conda run -n mlxjccl mlx.launch --verbose --backend jaccl \
  --hostfile hostfiles/hosts-2node.json \
  --env MLX_METAL_FAST_SYNCH=1 \
  --env HF_HUB_OFFLINE=1 \
  --env TRANSFORMERS_OFFLINE=1 -- \
  python scripts/jaccl_tps_bench.py \
  --model "$MODEL_DIR" \
  --prompt "Explain Thunderbolt RDMA in two sentences." \
  --max-tokens 128
```

Expected:

- Rank0 prints `world_size=2`.
- Rank0 prints `tokens_per_sec`.
- Result is recorded next to the 1-node run.

### RT-03.3: Benchmark Matrix Dry Run

Tier: T0

Command:

```bash
DRY_RUN=1 MODEL_DIR=/path/to/model ./scripts/run_benchmark_matrix.sh
```

Expected:

- Missing hostfiles are skipped with a clear message.
- Present hostfiles produce a dry-run result row.
- Output report includes the exact `mlx.launch` commands that would run.

## LAB-04 Runtime Tests: Rank0 And Worker Control Plane

### RT-04.1: Worker Registration

Tier: T2

Command:

```bash
MODEL_DIR="$MODEL_DIR" HOSTFILE="$HOSTFILE" ./scripts/run_openai_cluster_server.sh
```

Expected:

- Rank0 logs `control-plane listening`.
- Each worker logs `connected to control-plane`.
- Rank0 logs `all workers connected`.

### RT-04.2: Distributed Chat Request

Tier: T2

Command:

```bash
curl -s "http://$RANK0_HOST:$HTTP_PORT/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"hello"}],"max_tokens":16}'
```

Expected:

- HTTP response has `object: chat.completion`.
- Response includes `usage`.
- Server logs show one task broadcast to workers.
- Request completes without hanging.

## LAB-05 Runtime Tests: OpenAI-Compatible API Serving

### RT-05.1: Health And Model Discovery

Tier: T1 or T2

Command:

```bash
curl -s "http://$RANK0_HOST:$HTTP_PORT/health"
curl -s "http://$RANK0_HOST:$HTTP_PORT/v1/models"
curl -s "http://$RANK0_HOST:$HTTP_PORT/queue"

# Or run the API smoke wrapper:
RANK0_HOST="$RANK0_HOST" HTTP_PORT="$HTTP_PORT" ./scripts/run_api_smoke.sh
```

Expected:

- `/health` includes model id, rank, world size, queue size, queue max, expected worker ranks, connected worker ranks, and missing worker ranks.
- `/v1/models` returns the configured `MODEL_ID`.
- `/queue` reports current queue size and max.

### RT-05.2: Reject Wrong Model

Tier: T1 or T2

Command:

```bash
curl -i "http://$RANK0_HOST:$HTTP_PORT/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"model":"wrong-model","messages":[{"role":"user","content":"hello"}],"max_tokens":16}'
```

Expected:

- HTTP status is `400`.
- Error explains that only the configured model is served.

### RT-05.3: Reject Multi-Prompt Completion Batch

Tier: T1 or T2

Command:

```bash
curl -i "http://$RANK0_HOST:$HTTP_PORT/v1/completions" \
  -H 'Content-Type: application/json' \
  -d '{"prompt":["one","two"],"max_tokens":16}'
```

Expected:

- HTTP status is `400`.
- Error says only a single prompt is supported.

## LAB-06 Runtime Tests: Queue Backpressure

### RT-06.1: Saturate Queue

Tier: T2

Setup:

```bash
QUEUE_MAX=1 MODEL_DIR="$MODEL_DIR" HOSTFILE="$HOSTFILE" ./scripts/run_openai_cluster_server.sh
```

Command:

```bash
python3 scripts/load_test_openai_api.py \
  --url "http://$RANK0_HOST:$HTTP_PORT" \
  --concurrency 4 \
  --requests 8 \
  --max-tokens 128
```

Expected:

- Some requests complete successfully.
- At least one request returns `429`.
- Script reports success count, `429` count, p50 latency, and p95 latency.
- Server remains healthy after the test.

### RT-06.2: Queue Status During Load

Tier: T2

Command:

```bash
curl -s "http://$RANK0_HOST:$HTTP_PORT/queue"
```

Expected:

- Queue size changes while load is running.
- Queue size never exceeds `QUEUE_MAX`.

## LAB-07 Runtime Tests: Worker Failure Injection

### RT-07.1: Kill Worker During Request

Tier: T2

Setup:

```bash
MODEL_DIR="$MODEL_DIR" HOSTFILE="$HOSTFILE" REQ_TIMEOUT=30 WORKER_TIMEOUT=10 ./scripts/run_openai_cluster_server.sh
```

Command:

```bash
curl -i "http://$RANK0_HOST:$HTTP_PORT/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"Write a long explanation of RDMA."}],"max_tokens":512}'
```

In another terminal, kill the worker process on rank 1:

```bash
ssh macstudio2.local 'pkill -f openai_cluster_server.py || true'
```

Expected:

- Client receives a bounded `503` or `504` after failure handling is added.
- Rank0 does not hang forever in `rank0_wait_done()`.
- `/health` reports a missing or disconnected worker.

### RT-07.2: Recover After Stop And Restart

Tier: T2

Command:

```bash
./scripts/stop_openai_cluster_server.sh
MODEL_DIR="$MODEL_DIR" HOSTFILE="$HOSTFILE" ./scripts/run_openai_cluster_server.sh
```

Expected:

- Old processes are stopped on all hosts.
- Fresh startup reconnects all expected workers.
- A small chat completion succeeds.

## LAB-08 Runtime Tests: Streaming

### RT-08.1: Chat Streaming SSE

Tier: T1 or T2

Command:

```bash
python3 scripts/test_streaming.py \
  --url "http://$RANK0_HOST:$HTTP_PORT" \
  --prompt "Explain JACCL in one sentence." \
  --max-tokens 64
```

Expected:

- Test sees at least one `data:` chunk.
- Final event is `data: [DONE]`.
- Parsed chunks use `chat.completion.chunk`.

### RT-08.2: Streaming Curl Smoke Test

Tier: T1 or T2

Command:

```bash
curl -N "http://$RANK0_HOST:$HTTP_PORT/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"stream":true,"messages":[{"role":"user","content":"hello"}],"max_tokens":32}'
```

Expected:

- Output streams incrementally.
- Final line is `data: [DONE]`.

## LAB-09 Runtime Tests: Cluster Observability

### RT-09.1: Request Log Fields

Tier: T1 or T2

Command:

```bash
curl -s "http://$RANK0_HOST:$HTTP_PORT/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"hello"}],"max_tokens":32}'
```

Expected log fields:

- `request_id`
- `model`
- `kind`
- `world_size`
- `connected_workers`
- `queue_wait_seconds`
- `generation_seconds`
- `prompt_tokens`
- `completion_tokens`
- `tokens_per_sec`
- `status`

### RT-09.2: Slow Request Diagnosis

Tier: T2

Command:

```bash
python3 scripts/load_test_openai_api.py \
  --url "http://$RANK0_HOST:$HTTP_PORT" \
  --concurrency 2 \
  --requests 4 \
  --max-tokens 256
```

Expected:

- Logs distinguish queue wait time from generation time.
- Token throughput can be compared with `scripts/jaccl_tps_bench.py`.

## LAB-10 Runtime Tests: Capacity Planning

### RT-10.1: Full Cluster Readiness Run

Tier: T2 or T4

Command:

```bash
./scripts/verify_cluster.sh
MODEL_DIR="$MODEL_DIR" HOSTFILE="$HOSTFILE" ./scripts/verify_model_sync.sh
MODEL_DIR="$MODEL_DIR" ./scripts/run_benchmark_matrix.sh
```

Expected:

- Cluster connectivity passes.
- Model sync passes.
- Benchmark output includes all available hostfiles.

### RT-10.2: API Capacity Run

Tier: T2 or T4

Command:

```bash
python3 scripts/load_test_openai_api.py \
  --url "http://$RANK0_HOST:$HTTP_PORT" \
  --concurrency 1 \
  --requests 5 \
  --max-tokens 128

python3 scripts/load_test_openai_api.py \
  --url "http://$RANK0_HOST:$HTTP_PORT" \
  --concurrency 2 \
  --requests 10 \
  --max-tokens 128

python3 scripts/load_test_openai_api.py \
  --url "http://$RANK0_HOST:$HTTP_PORT" \
  --concurrency 4 \
  --requests 20 \
  --max-tokens 128
```

Expected:

- Student records p50 latency, p95 latency, success count, error count, and tokens/sec.
- Result identifies the first concurrency level where latency or errors become unacceptable.
- Student recommends `QUEUE_MAX` and `REQ_TIMEOUT` for the tested model and hardware.

## When Adding A New Lab

Every new lab should add one section to this file with:

- At least one static or unit test when possible.
- At least one hardware-backed runtime test when the lab touches cluster behavior.
- Exact commands copied from the repo's real scripts.
- Expected output or HTTP status.
- Required test tier.
- Any artifacts students should save.
