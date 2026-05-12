# Rank0 And Worker Control Plane

This repository runs one Python server process per MLX distributed rank. Rank0
owns the HTTP API. Worker ranks do not expose HTTP; they connect back to rank0
over a small TCP control plane and wait for generation tasks.

The key production lesson is that distributed sharded inference needs all ranks
to enter `generate()` for the same request. If rank0 generates but a worker rank
does not, collective operations can hang.

## Runtime Roles

| Role | Where | Responsibility |
| --- | --- | --- |
| Rank0 | first host in the JACCL hostfile | load sharded model, accept worker control-plane sockets, expose FastAPI HTTP endpoints, queue requests, broadcast generation tasks |
| Worker rank | every other host in the JACCL hostfile | load sharded model, connect to rank0 control plane, wait for tasks, call `generate()`, send `done` |
| Client | any machine that can reach rank0 HTTP | call `/v1/models`, `/v1/chat/completions`, or `/v1/completions` |

## Process Startup

The launcher starts every rank with the same Python file:

```bash
conda run -n "$ENV_NAME" mlx.launch --verbose --backend jaccl \
  --hostfile "$HOSTFILE" \
  --env MODEL_DIR="$MODEL_DIR" \
  --env CTRL_HOST="$CTRL_HOST" \
  --env CTRL_PORT="$CTRL_PORT" -- \
  "$SERVER_PY"
```

In `server/openai_cluster_server.py`:

1. every rank calls `mx.distributed.init()`
2. every rank loads the model through `sharded_load_with_fallback(MODEL_DIR)`
3. rank0 starts `rank0_accept_workers()` in a background thread
4. rank0 waits for all worker sockets
5. rank0 starts Uvicorn
6. workers enter `worker_loop(rank)`

## Control-Plane Protocol

The control plane uses length-prefixed JSON messages over TCP.

Framing:

```text
4-byte big-endian message length
UTF-8 JSON body
```

Messages:

| Direction | Message | Purpose |
| --- | --- | --- |
| worker -> rank0 | `{"type":"hello","rank":N}` | register worker socket |
| rank0 -> worker | `{"type":"task","prompt":"...","max_tokens":128}` | ask worker to enter `generate()` |
| worker -> rank0 | `{"type":"done","rank":N}` | report that worker generation returned |

## Request Flow

```text
client
  -> rank0 FastAPI endpoint
  -> request validation
  -> prompt construction
  -> asyncio queue
  -> _queue_worker()
  -> rank0_broadcast_task()
  -> worker_loop() on each worker
  -> generate() on rank0 and all workers
  -> rank0_wait_done()
  -> OpenAI-shaped HTTP response
```

For chat completions:

```text
POST /v1/chat/completions
  -> chat_completions()
  -> _build_chat_prompt()
  -> _queue.put_nowait(("chat", prompt, max_t, fut, False))
  -> _queue_worker()
```

For text completions:

```text
POST /v1/completions
  -> completions()
  -> _queue.put_nowait(("completions", prompt, max_t, fut, False))
  -> _queue_worker()
```

## Why All Ranks Must Generate

`mlx-lm` sharded generation uses distributed communication under the hood. The
workers call `generate()` even though only rank0 needs the decoded text because
the distributed computation must stay synchronized.

In the current server:

- rank0 broadcasts the same prompt and `max_tokens` to all workers
- each worker calls `generate(_model, _tok, prompt, max_tokens=max_tokens)`
- rank0 calls `generate()` for the same request
- rank0 waits for every worker to send `done`

If a worker misses the task, disconnects, or never sends `done`, rank0 can wait
indefinitely until worker-failure handling is added.

## Ports

| Port | Default | Owner | Purpose |
| --- | ---: | --- | --- |
| HTTP | `8080` | rank0 | OpenAI-compatible API |
| Control plane | `18080` | rank0 | worker task coordination |

The launcher maps user-facing `HTTP_HOST` and `HTTP_PORT` to the server's
`HOST` and `PORT` environment variables.

## Observable Logs

Startup should show:

```text
[rank0] control-plane listening on 0.0.0.0:18080
[worker 1] connected to control-plane RANK0_HOST:18080
[rank0] worker connected rank=1 from (...)
[rank0] all workers connected
```

During request debugging, these are the important code boundaries:

- `rank0_broadcast_task()` sends work to workers
- `worker_loop()` receives tasks and calls `generate()`
- `rank0_wait_done()` waits for worker completion
- `_queue_worker()` decides whether the request is streaming or non-streaming

## Known Fragile Areas

- `rank0_wait_done()` has a `WORKER_TIMEOUT`, but a failed distributed generation still requires a clean restart before trusting the cluster again.
- Worker socket disconnects are surfaced through `/health`, but there is no automatic worker process restart yet.
- Streaming request timeout handling is weaker than non-streaming timeout handling.
- Generation is synchronous inside the queue worker, so requests are serialized.

These are intentional future lab topics.
