# Lab 05: OpenAI-Compatible API Serving

In this lab, students operate the rank0 HTTP API and verify that the local Mac
cluster exposes a small OpenAI-compatible surface for model discovery, chat
completions, text completions, queue state, and cluster-aware health.

This lab is about serving behavior, not model quality. Students should be able
to prove the server is running, the expected model is exposed, requests are
validated, and `/health` reflects worker connectivity.

## Learning Goals

- Start the rank0 HTTP API through `scripts/run_openai_cluster_server.sh`.
- Verify `/v1/models`, `/v1/chat/completions`, `/v1/completions`, `/queue`, and `/health`.
- Understand which OpenAI-compatible request shapes this repo supports.
- Validate cluster-aware health fields before running load or failure labs.

## Repo Files

- `server/openai_cluster_server.py`
- `server/health_status.py`
- `tests/test_health_shape.py`
- `scripts/run_openai_cluster_server.sh`
- `scripts/stop_openai_cluster_server.sh`
- `docs/runtime-tests.md`

## Hardware Needed

| Path | Hardware |
| --- | --- |
| Health shape tests | Local checkout only |
| 1-node API smoke test | One Mac with local MLX model |
| 2-node API smoke test | Two Macs, SSH, RDMA, synced `MODEL_DIR` |

## Step 1: Run Health Shape Tests

These tests do not need MLX or a cluster:

```bash
python3 -m unittest tests/test_health_shape.py
```

Expected:

- single-rank health is `ok`
- fully connected workers are `ok`
- missing workers produce `status: degraded`
- existing top-level fields remain present

## Step 2: Start The Server

For a 2-node cluster:

```bash
MODEL_DIR="$MODEL_DIR" HOSTFILE=hostfiles/hosts-2node.json ./scripts/run_openai_cluster_server.sh
```

For a single-node smoke test:

```bash
MODEL_DIR="$MODEL_DIR" HOSTFILE=hostfiles/hosts-1node.json ./scripts/run_openai_cluster_server.sh
```

## Step 3: Check Health

```bash
curl -s "http://$RANK0_HOST:8080/health"
```

Expected fields:

- `ok`
- `status`
- `world_size`
- `rank`
- `model`
- `queue_size`
- `queue_max`
- `workers_expected`
- `workers_connected`
- `expected_worker_ranks`
- `connected_worker_ranks`
- `missing_worker_ranks`
- `http`
- `control_plane`

For a healthy 2-node server, `missing_worker_ranks` should be empty and
`workers_connected` should be `1`.

## Step 4: Check Model Discovery

```bash
curl -s "http://$RANK0_HOST:8080/v1/models"
```

Expected:

- response object is `list`
- `data[0].id` equals the configured `MODEL_ID`

## Step 5: Send A Chat Completion

```bash
curl -s "http://$RANK0_HOST:8080/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"hello"}],"max_tokens":16}'
```

Expected:

- response object is `chat.completion`
- `choices[0].message.content` exists
- `usage.prompt_tokens` and `usage.completion_tokens` exist
- `timing.tokens_per_sec` exists

## Step 6: Send A Text Completion

```bash
curl -s "http://$RANK0_HOST:8080/v1/completions" \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"Explain RDMA in one sentence.","max_tokens":32}'
```

Expected:

- response object is `text_completion`
- `choices[0].text` exists
- `usage` exists

## Step 7: Verify Request Rejection

Wrong model:

```bash
curl -i "http://$RANK0_HOST:8080/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"model":"wrong-model","messages":[{"role":"user","content":"hello"}],"max_tokens":16}'
```

Expected: HTTP `400`.

Unsupported prompt batch:

```bash
curl -i "http://$RANK0_HOST:8080/v1/completions" \
  -H 'Content-Type: application/json' \
  -d '{"prompt":["one","two"],"max_tokens":16}'
```

Expected: HTTP `400`.

## Runtime Test Record

Use this format when recording cluster results:

```markdown
## Runtime Test Result

- Lab: LAB-05 OpenAI-Compatible API Serving
- Test id: RT-05.1
- Date:
- Operator:
- Model:
- Hostfile:
- World size:
- Mac hardware:
- Command: curl -s "http://$RANK0_HOST:8080/health"
- Expected: health includes worker connectivity and queue fields
- Actual:
- Result: PASS | FAIL | BLOCKED
- Notes:
```

## Completion Checklist

- `python3 -m unittest tests/test_health_shape.py` passes.
- `/health` reports cluster-aware worker state.
- `/v1/models` exposes the configured model id.
- chat completions work.
- text completions work.
- wrong model requests return `400`.
- multi-prompt completion batches return `400`.
- Runtime test results are recorded using the template above.
