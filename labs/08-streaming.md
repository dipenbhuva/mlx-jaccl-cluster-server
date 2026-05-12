# Lab 08: Streaming

In this lab, students compare normal JSON responses with Server-Sent Events
streaming from the rank0 API.

The server supports `stream=true` when the installed `mlx-lm` version exposes
`stream_generate`. Streaming still uses the same distributed control plane:
rank0 broadcasts the task, all ranks enter generation, rank0 streams decoded
chunks to the client, and the stream ends with `data: [DONE]`.

## Learning Goals

- Send a streaming chat completion request.
- Parse SSE `data:` chunks.
- Verify the final `data: [DONE]` event.
- Compare streaming and non-streaming API behavior.

## Repo Files

- `scripts/test_streaming.py`
- `tests/test_streaming_parser.py`
- `server/openai_cluster_server.py`
- `docs/runtime-tests.md`

## Hardware Needed

| Path | Hardware |
| --- | --- |
| SSE parser tests | Local checkout only |
| Streaming runtime test | One or more Macs with a running server and `stream_generate` support |
| Distributed streaming runtime test | Two or more Macs, SSH, RDMA, synced `MODEL_DIR` |

## Step 1: Run Local Parser Tests

```bash
python3 -m unittest tests/test_streaming_parser.py
```

Expected:

- SSE `data:` events are parsed
- comments are ignored
- multiline data events are handled
- invalid script arguments are rejected

## Step 2: Start The Server

```bash
MODEL_DIR="$MODEL_DIR" HOSTFILE=hostfiles/hosts-2node.json ./scripts/run_openai_cluster_server.sh
```

For a single-node smoke test:

```bash
MODEL_DIR="$MODEL_DIR" HOSTFILE=hostfiles/hosts-1node.json ./scripts/run_openai_cluster_server.sh
```

## Step 3: Validate Chat Streaming

```bash
python3 scripts/test_streaming.py \
  --url "http://$RANK0_HOST:8080" \
  --prompt "Explain JACCL in one sentence." \
  --max-tokens 64
```

Expected:

```text
stream_ok=true chunks=N done=true
```

Where `N` is at least `1`.

## Step 4: Inspect Raw SSE Output

```bash
curl -N "http://$RANK0_HOST:8080/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"stream":true,"messages":[{"role":"user","content":"hello"}],"max_tokens":32}'
```

Expected:

- output arrives as `data:` events
- JSON chunk objects use `chat.completion.chunk`
- final event is `data: [DONE]`

## Step 5: Validate Text Completion Streaming

```bash
python3 scripts/test_streaming.py \
  --url "http://$RANK0_HOST:8080" \
  --endpoint completions \
  --prompt "Explain RDMA in one sentence." \
  --max-tokens 64
```

Expected:

- at least one JSON data chunk
- final `[DONE]` event
- chunk object is `text_completion`

## Step 6: Confirm Non-Streaming Still Works

```bash
curl -s "http://$RANK0_HOST:8080/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"hello"}],"max_tokens":16}'
```

Expected:

- response object is `chat.completion`
- response includes `usage`

## Runtime Test Record

Use this format when recording cluster results:

```markdown
## Runtime Test Result

- Lab: LAB-08 Streaming
- Test id: RT-08.1
- Date:
- Operator:
- Model:
- Hostfile:
- World size:
- Mac hardware:
- Command: python3 scripts/test_streaming.py --url "http://$RANK0_HOST:8080" --prompt "Explain JACCL in one sentence."
- Expected: at least one chunk and final data: [DONE]
- Actual:
- Result: PASS | FAIL | BLOCKED
- Notes:
```

## Completion Checklist

- `python3 -m unittest tests/test_streaming_parser.py` passes.
- Chat streaming emits at least one JSON chunk.
- Text completion streaming emits at least one JSON chunk.
- Final streaming event is `data: [DONE]`.
- Non-streaming completions still work after a streaming request.
- Runtime test results are recorded using the template above.
