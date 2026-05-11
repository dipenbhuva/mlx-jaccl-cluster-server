# Lab 04: Rank0 And Worker Control Plane

In this lab, students trace one API request through the distributed server:
rank0 receives HTTP traffic, broadcasts a task to worker ranks, and all ranks
enter `generate()` for the same prompt.

This lab is intentionally observational. Students should understand the flow
before changing failure handling in later labs.

## Learning Goals

- Explain why only rank0 exposes HTTP.
- Explain how worker ranks register with rank0.
- Trace one `/v1/chat/completions` request through the queue and control plane.
- Explain why all ranks must enter `generate()` for every request.

## Repo Files

- `server/openai_cluster_server.py`
- `docs/control-plane.md`
- `scripts/run_openai_cluster_server.sh`
- `scripts/stop_openai_cluster_server.sh`
- `hostfiles/hosts-2node.json`
- `docs/runtime-tests.md`

## Hardware Needed

| Path | Hardware |
| --- | --- |
| Code walkthrough | Local checkout only |
| Runtime observation | Two Macs, SSH, RDMA, synced `MODEL_DIR` |

## Step 1: Read The Control-Plane Map

Read:

```bash
less docs/control-plane.md
```

Find these functions in `server/openai_cluster_server.py`:

- `rank0_accept_workers()`
- `rank0_wait_for_workers()`
- `rank0_broadcast_task()`
- `rank0_wait_done()`
- `worker_loop()`
- `_queue_worker()`
- `chat_completions()`

## Step 2: Start A Two-Node Server

Use a synced model path from Lab 02:

```bash
MODEL_DIR="$MODEL_DIR" HOSTFILE=hostfiles/hosts-2node.json ./scripts/run_openai_cluster_server.sh
```

Expected startup logs:

```text
[rank0] control-plane listening on 0.0.0.0:18080
[worker 1] connected to control-plane ...
[rank0] worker connected rank=1 from ...
[rank0] all workers connected
```

## Step 3: Send A Chat Request

In another terminal:

```bash
curl -s "http://$RANK0_HOST:8080/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"hello"}],"max_tokens":16}'
```

Expected:

- response object is `chat.completion`
- response includes `usage`
- request returns without hanging

## Step 4: Trace The Request In Code

Follow this path:

```text
chat_completions()
  -> _build_chat_prompt()
  -> _queue.put_nowait(...)
  -> _queue_worker()
  -> rank0_broadcast_task(...)
  -> worker_loop(...)
  -> generate(...) on worker
  -> generate(...) on rank0
  -> rank0_wait_done(...)
  -> fut.set_result(...)
```

Answer these questions:

- Where is model name validation performed?
- Where is the request rejected if the queue is full?
- Which function sends the prompt to workers?
- Which function blocks until workers send `done`?
- Why does the worker discard the generated text?

## Step 5: Observe Queue State

While the server is running:

```bash
curl -s "http://$RANK0_HOST:8080/queue"
```

Expected:

- output contains `size`
- output contains `max`

The queue is intentionally simple in the current server. Backpressure behavior
is covered in Lab 06.

## Runtime Test Record

Use this format when recording cluster results:

```markdown
## Runtime Test Result

- Lab: LAB-04 Rank0 And Worker Control Plane
- Test id: RT-04.2
- Date:
- Operator:
- Model:
- Hostfile: hostfiles/hosts-2node.json
- World size: 2
- Mac hardware:
- Command: curl -s "http://$RANK0_HOST:8080/v1/chat/completions" ...
- Expected: chat.completion response; no hang
- Actual:
- Result: PASS | FAIL | BLOCKED
- Notes:
```

## Completion Checklist

- Student can identify rank0 and worker responsibilities.
- Startup logs show worker registration.
- A chat completion succeeds on the two-node server.
- Student can trace the request through the function list above.
- Student can explain why every rank must enter `generate()`.
- Runtime test results are recorded using the template above.
