# Lab 07: Worker Failure Injection

In this lab, students intentionally break a worker rank while a request is in
flight and observe how rank0 reports the failure instead of waiting forever.

Distributed sharded generation is fragile when one rank disappears. The point
of this lab is not to make the cluster magically recover mid-generation. The
point is to bound the failure, surface a useful client error, mark health as
degraded, and restart cleanly.

## Learning Goals

- Understand what happens when a worker rank disappears.
- Verify rank0 returns a bounded `503` or `504` instead of hanging forever.
- Verify `/health` reports missing worker ranks after disconnect.
- Practice stopping and restarting the cluster after a failed distributed run.

## Repo Files

- `server/openai_cluster_server.py`
- `server/worker_control.py`
- `tests/test_worker_control.py`
- `scripts/run_openai_cluster_server.sh`
- `scripts/stop_openai_cluster_server.sh`
- `docs/runtime-tests.md`

## Hardware Needed

| Path | Hardware |
| --- | --- |
| Worker control tests | Local checkout only |
| Failure injection | Two Macs, SSH, RDMA, synced `MODEL_DIR` |

## Step 1: Run Local Worker Control Tests

```bash
python3 -m unittest tests/test_worker_control.py
```

Expected:

- expected worker ranks are computed from `world_size`
- missing worker ranks are detected
- rank lists are formatted consistently for error messages

## Step 2: Start With A Short Worker Timeout

Use a shorter timeout for the lab so failures are visible quickly:

```bash
WORKER_TIMEOUT=10 REQ_TIMEOUT=20 \
MODEL_DIR="$MODEL_DIR" \
HOSTFILE=hostfiles/hosts-2node.json \
./scripts/run_openai_cluster_server.sh
```

Expected startup logs:

```text
[rank0] control-plane listening on 0.0.0.0:18080
[worker 1] connected to control-plane ...
[rank0] all workers connected
```

## Step 3: Start A Long Request

In another terminal:

```bash
curl -i "http://$RANK0_HOST:8080/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"Write a long explanation of Thunderbolt RDMA for AI clusters."}],"max_tokens":512}'
```

## Step 4: Kill A Worker During The Request

While the request is running:

```bash
ssh macstudio2.local 'pkill -f openai_cluster_server.py || true'
```

Expected:

- the client gets a bounded error instead of hanging forever
- non-streaming requests should surface `503` for worker control-plane failures
- rank0 logs the worker disconnect or timeout

## Step 5: Check Health

```bash
curl -s "http://$RANK0_HOST:8080/health"
```

Expected:

- `ok` is `false`
- `status` is `degraded`
- `missing_worker_ranks` includes the killed rank

## Step 6: Restart Cleanly

```bash
./scripts/stop_openai_cluster_server.sh
WORKER_TIMEOUT=10 REQ_TIMEOUT=20 \
MODEL_DIR="$MODEL_DIR" \
HOSTFILE=hostfiles/hosts-2node.json \
./scripts/run_openai_cluster_server.sh
```

Then verify a small request:

```bash
curl -s "http://$RANK0_HOST:8080/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"hello"}],"max_tokens":16}'
```

## Runtime Test Record

Use this format when recording cluster results:

```markdown
## Runtime Test Result

- Lab: LAB-07 Worker Failure Injection
- Test id: RT-07.1
- Date:
- Operator:
- Model:
- Hostfile: hostfiles/hosts-2node.json
- World size: 2
- Mac hardware:
- Command: kill worker during long chat completion
- Expected: bounded 503/504; health degraded; restart succeeds
- Actual:
- Result: PASS | FAIL | BLOCKED
- Notes:
```

## Completion Checklist

- `python3 -m unittest tests/test_worker_control.py` passes.
- Server starts with `WORKER_TIMEOUT` set.
- Killing a worker during a request returns a bounded client error.
- `/health` reports missing worker ranks.
- `scripts/stop_openai_cluster_server.sh` cleans up old processes.
- A fresh restart reconnects all workers.
- Runtime test results are recorded using the template above.
