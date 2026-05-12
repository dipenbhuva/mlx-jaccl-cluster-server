# AI Accelerator Labs Construction Plan

This document is the working tracker for turning this repository into a
hands-on production AI lab around serving a large LLM from a cluster of Mac
machines using MLX, JACCL, RDMA over Thunderbolt, and a rank0
OpenAI-compatible API.

The goal is to build the labs one PR at a time. Each PR should leave the repo
in a runnable state, include clear acceptance checks, and update the status
tables below.

Runtime tests for each lab are tracked in `docs/runtime-tests.md`. Every lab PR
should update both this plan and the runtime test matrix.

## Status Legend

| Status | Meaning |
| --- | --- |
| Planned | Scoped, not started |
| Ready | Requirements are clear enough to implement |
| In progress | Actively being built |
| Blocked | Needs hardware, design decision, or dependency |
| Done | Implemented, documented, and verified |

## Current Status

| Item | Scope | Status |
| --- | --- | --- |
| LAB-TRACKER | Create this construction plan and tracking doc | Done |
| RUNTIME-TESTS | Create runtime test matrix for every lab | Done |
| LAB-01 | Hostfile and RDMA topology validation | Done |
| LAB-02 | Model sync across Mac nodes | Done |
| LAB-03 | 1-node, 2-node, and 4-node benchmark comparison | Done |
| LAB-04 | Rank0 and worker control-plane walkthrough | Done |
| LAB-05 | OpenAI-compatible API serving lab | Done |
| LAB-06 | Queue backpressure and concurrency lab | Done |
| LAB-07 | Worker failure injection and timeout handling | Done |
| LAB-08 | Streaming completions lab | Done |
| LAB-09 | Cluster observability lab | Done |
| LAB-10 | Capacity planning runbook | Planned |

## PR Sequence

Build in this order. Later PRs can rely on scripts and docs from earlier PRs.

| PR | Deliverable | Main files | Verification |
| --- | --- | --- | --- |
| PR-001 | Hostfile validator and first lab | `scripts/validate_hostfile.py`, `labs/01-hostfile-and-rdma.md`, `tests/test_validate_hostfile.py` | `docs/runtime-tests.md` RT-01.1 through RT-01.3 |
| PR-002 | Model sync checker and second lab | `scripts/verify_model_sync.sh`, `labs/02-model-sync.md` | `docs/runtime-tests.md` RT-02.1 through RT-02.3 |
| PR-003 | Benchmark runner and scaling worksheet | `scripts/run_benchmark_matrix.sh`, `labs/03-benchmark-scaling.md`, `docs/benchmark-template.md` | `docs/runtime-tests.md` RT-03.1 through RT-03.3 |
| PR-004 | Control-plane architecture lab | `docs/control-plane.md`, `labs/04-rank0-worker-control-plane.md` | `docs/runtime-tests.md` RT-04.1 and RT-04.2 |
| PR-005 | Cluster-aware health endpoint | `server/openai_cluster_server.py`, `labs/05-openai-api-serving.md`, `tests/test_health_shape.py` | `docs/runtime-tests.md` RT-05.1 through RT-05.3 |
| PR-006 | Load test and backpressure lab | `scripts/load_test_openai_api.py`, `labs/06-queue-backpressure.md` | `docs/runtime-tests.md` RT-06.1 and RT-06.2 |
| PR-007 | Worker failure lab | `server/openai_cluster_server.py`, `labs/07-worker-failure.md` | `docs/runtime-tests.md` RT-07.1 and RT-07.2 |
| PR-008 | Streaming test lab | `scripts/test_streaming.py`, `labs/08-streaming.md` | `docs/runtime-tests.md` RT-08.1 and RT-08.2 |
| PR-009 | Observability lab | `server/openai_cluster_server.py`, `labs/09-observability.md` | `docs/runtime-tests.md` RT-09.1 and RT-09.2 |
| PR-010 | Capacity planning package | `labs/10-capacity-planning.md`, `docs/runbook.md` | `docs/runtime-tests.md` RT-10.1 and RT-10.2 |

## Lab Details

### LAB-01: Hostfile And RDMA Topology

Students learn how JACCL hostfiles map to the physical Thunderbolt mesh.

Existing repo anchors:

- `hostfiles/hosts.json.example`
- `hostfiles/hosts-1node.json`
- `hostfiles/hosts-2node.json`
- `scripts/verify_cluster.sh`

Build:

- Add `scripts/validate_hostfile.py`.
- Add `labs/01-hostfile-and-rdma.md`.
- Add tests for valid and invalid hostfiles.

Acceptance checks:

```bash
python3 scripts/validate_hostfile.py hostfiles/hosts-1node.json
python3 scripts/validate_hostfile.py hostfiles/hosts-2node.json
python3 scripts/validate_hostfile.py hostfiles/hosts.json.example
python3 -m unittest tests/test_validate_hostfile.py
python3 -m pytest tests/test_validate_hostfile.py
```

Test cases:

- Valid 1-node hostfile passes.
- Valid 2-node hostfile passes.
- Valid 4-node example passes.
- Missing `ssh` fails.
- Rank0 with empty `ips` fails.
- `rdma` row length different from node count fails.
- Diagonal `rdma` entry not `null` fails.
- Invalid JSON fails with a useful error.

### LAB-02: Model Sync Across Nodes

Students learn that `MODEL_DIR` must exist at the same path on every Mac.

Existing repo anchors:

- `MODEL_DIR` handling in `scripts/run_openai_cluster_server.sh`
- model sync instructions in `docs/from-scratch.md`

Build:

- Add `scripts/verify_model_sync.sh`.
- Add `labs/02-model-sync.md`.

Acceptance checks:

```bash
bash -n scripts/verify_model_sync.sh
MODEL_DIR=/path/to/model HOSTFILE=hostfiles/hosts-2node.json ./scripts/verify_model_sync.sh
```

Test cases:

- Missing `MODEL_DIR` exits nonzero.
- Missing `HOSTFILE` exits nonzero.
- Local `MODEL_DIR` missing exits nonzero.
- Each host prints `OK` or `MISSING`.
- Any missing remote path exits nonzero.

### LAB-03: Benchmark Scaling

Students measure whether more Mac nodes improve tokens/sec for the same model
and prompt.

Existing repo anchors:

- `scripts/jaccl_tps_bench.py`
- `hostfiles/hosts-1node.json`
- `hostfiles/hosts-2node.json`
- user-created 4-node `hostfiles/hosts.json`

Build:

- Add `scripts/run_benchmark_matrix.sh`.
- Add `docs/benchmark-template.md`.
- Add `labs/03-benchmark-scaling.md`.

Acceptance checks:

```bash
bash -n scripts/run_benchmark_matrix.sh
DRY_RUN=1 MODEL_DIR=/path/to/model ./scripts/run_benchmark_matrix.sh
```

Test cases:

- Script skips missing hostfiles with a clear message.
- Script captures `world_size`, `prompt_tokens`, `gen_tokens`, `seconds`, and `tokens_per_sec`.
- Results are written to a timestamped Markdown or JSON file.

### LAB-04: Rank0 And Worker Control Plane

Students trace why every rank must enter `generate()` for each request.

Existing repo anchors:

- `rank0_accept_workers()`
- `rank0_broadcast_task()`
- `worker_loop()`
- `_queue_worker()`

Build:

- Add `docs/control-plane.md`.
- Add `labs/04-rank0-worker-control-plane.md`.

Acceptance checks:

```bash
MODEL_DIR=/path/to/model HOSTFILE=hostfiles/hosts-2node.json ./scripts/run_openai_cluster_server.sh
curl -s http://RANK0_HOST:8080/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"hello"}],"max_tokens":16}'
```

Test cases:

- Diagram shows HTTP request path from rank0 to worker ranks.
- Lab explains why a worker that misses `generate()` can hang the request.
- Lab includes a safe observation exercise before any code modification.

### LAB-05: OpenAI-Compatible API Serving

Students operate the rank0 HTTP server and verify the response surface.

Existing repo anchors:

- `GET /v1/models`
- `POST /v1/chat/completions`
- `POST /v1/completions`
- `GET /health`
- `GET /queue`

Build:

- Expand `/health` with cluster-aware information.
- Add `labs/05-openai-api-serving.md`.
- Add response-shape tests where possible without MLX hardware.

Acceptance checks:

```bash
python3 -m unittest tests/test_health_shape.py
curl -s http://RANK0_HOST:8080/health
curl -s http://RANK0_HOST:8080/v1/models
curl -s http://RANK0_HOST:8080/queue
```

Test cases:

- `/v1/models` returns configured `MODEL_ID`.
- Wrong request model returns `400`.
- Prompt list with more than one completion prompt returns `400`.
- `/health` reports rank, world size, queue size, and worker connectivity.

### LAB-06: Queue Backpressure

Students learn why a distributed LLM server needs admission control.

Existing repo anchors:

- `QUEUE_MAX`
- `REQ_TIMEOUT`
- `_queue_worker()`

Build:

- Add `scripts/load_test_openai_api.py`.
- Add `labs/06-queue-backpressure.md`.

Acceptance checks:

```bash
python3 -m unittest tests/test_load_test_stats.py
QUEUE_MAX=1 MODEL_DIR=/path/to/model HOSTFILE=hostfiles/hosts-2node.json ./scripts/run_openai_cluster_server.sh
python3 scripts/load_test_openai_api.py --url http://RANK0_HOST:8080 --concurrency 4 --requests 8
```

Test cases:

- Script reports success count, error count, `429` count, p50 latency, and p95 latency.
- With `QUEUE_MAX=1`, concurrent traffic produces at least one `429`.
- Server remains usable after rejected requests.

### LAB-07: Worker Failure Injection

Students learn how distributed serving fails when one rank disappears.

Existing repo anchors:

- `rank0_wait_done()`
- `rank0_broadcast_task()`
- `worker_loop()`

Build:

- Add bounded worker wait timeouts.
- Detect broken sockets.
- Return a useful HTTP error for failed distributed generation.
- Add `labs/07-worker-failure.md`.

Acceptance checks:

```bash
python3 -m unittest tests/test_worker_control.py
MODEL_DIR=/path/to/model HOSTFILE=hostfiles/hosts-2node.json ./scripts/run_openai_cluster_server.sh
# In another terminal, kill the worker rank process on node 2 during a long request.
```

Test cases:

- Worker disconnect is detected.
- Rank0 does not hang forever.
- Client receives `503` or `504`.
- `/health` changes to degraded after worker loss.

### LAB-08: Streaming

Students compare normal JSON responses with SSE streaming.

Existing repo anchors:

- `stream_generate`
- `_stream_generator()`
- streaming branch in `_queue_worker()`

Build:

- Add `scripts/test_streaming.py`.
- Add `labs/08-streaming.md`.

Acceptance checks:

```bash
python3 -m unittest tests/test_streaming_parser.py
python3 scripts/test_streaming.py --url http://RANK0_HOST:8080 --prompt "Explain RDMA in one sentence."
```

Test cases:

- Streaming chat request receives at least one `data:` chunk.
- Final event is `data: [DONE]`.
- Non-streaming request still works after streaming request.
- If `stream_generate` is unavailable, server returns the existing `400` with a clear detail message.

### LAB-09: Cluster Observability

Students collect enough runtime data to debug a slow or stuck Mac cluster.

Existing repo anchors:

- queue timing in `_queue_worker()`
- token counting through `_tok_len()`
- `timing` response object

Build:

- Add request ids to all requests.
- Add structured logs.
- Add queue wait time and connected rank count to logs.
- Add `labs/09-observability.md`.

Acceptance checks:

```bash
python3 -m unittest tests/test_observability.py
curl -s http://RANK0_HOST:8080/v1/chat/completions \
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

### LAB-10: Capacity Planning

Students produce a practical answer to: how many users can this Mac cluster
serve for a specific model and latency target?

Existing repo anchors:

- benchmark script
- server queue settings
- OpenAI-compatible HTTP endpoint

Build:

- Add `labs/10-capacity-planning.md`.
- Add `docs/runbook.md`.
- Add a result template for reporting throughput and latency.

Acceptance checks:

```bash
./scripts/verify_cluster.sh
MODEL_DIR=/path/to/model ./scripts/verify_model_sync.sh
MODEL_DIR=/path/to/model ./scripts/run_benchmark_matrix.sh
python3 scripts/load_test_openai_api.py --url http://RANK0_HOST:8080 --concurrency 2 --requests 10
```

Student deliverable:

- model name
- Mac hardware per node
- world size
- hostfile used
- prompt length
- max output tokens
- p50 and p95 latency
- tokens/sec
- observed bottleneck
- recommended `QUEUE_MAX` and `REQ_TIMEOUT`

## Repo-Wide Verification Commands

These commands should eventually become the standard pre-PR checklist.

```bash
bash -n scripts/run_openai_cluster_server.sh
bash -n scripts/stop_openai_cluster_server.sh
bash -n scripts/verify_cluster.sh
bash -n scripts/verify_model_sync.sh
bash -n scripts/run_benchmark_matrix.sh
python3 -m py_compile server/openai_cluster_server.py server/health_status.py server/worker_control.py server/observability.py scripts/jaccl_tps_bench.py scripts/load_test_openai_api.py scripts/test_streaming.py
python3 scripts/validate_hostfile.py hostfiles/hosts-1node.json
python3 scripts/validate_hostfile.py hostfiles/hosts-2node.json
python3 scripts/validate_hostfile.py hostfiles/hosts.json.example
python3 -m pytest
```

Hardware-backed checks should be run separately because they require real Mac
nodes, RDMA, JACCL, SSH, and a local MLX model path.

## Hardware-Backed Smoke Test

Run this before marking any cluster behavior as done.

```bash
./scripts/verify_cluster.sh
MODEL_DIR=/path/to/model HOSTFILE=hostfiles/hosts-2node.json ./scripts/verify_model_sync.sh
MODEL_DIR=/path/to/model HOSTFILE=hostfiles/hosts-2node.json ./scripts/run_openai_cluster_server.sh
curl -s http://RANK0_HOST:8080/health
curl -s http://RANK0_HOST:8080/v1/models
curl -s http://RANK0_HOST:8080/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"hello"}],"max_tokens":16}'
./scripts/stop_openai_cluster_server.sh
```

## Maintenance Rules

- Every lab PR must update the Current Status table.
- Every lab PR must update `docs/runtime-tests.md`.
- Every script PR must include a command example in the matching lab.
- Hardware-dependent behavior must include a manual smoke test.
- Non-hardware behavior should include automated tests.
- Keep labs tied to this repo's real architecture: hostfiles, JACCL, RDMA,
  `mlx.launch`, model sync, rank0 HTTP, worker control plane, queueing, and
  distributed `generate()`.
