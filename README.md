# MLX JACCL Cluster Server

This repo helps you stand up a multi‑Mac **MLX** cluster using **JACCL** (RDMA over Thunderbolt) and expose it via **OpenAI-compatible HTTP endpoints** from rank 0.

You get:

- **From-scratch runbook** (`docs/from-scratch.md`)
- JACCL **hostfile template** (`hostfiles/hosts.json.example`)
- **Distributed tokens/sec benchmark** (`scripts/jaccl_tps_bench.py`)
- **OpenAI-compatible server** (rank0 HTTP + all ranks participate in `generate()`)
  - `GET /v1/models`
  - `POST /v1/chat/completions`
  - `POST /v1/completions`
  - request **queue + backpressure**
  (`server/openai_cluster_server.py`)
- Start/stop/verify helper scripts (`scripts/`)
- **AI Accelerator lab construction plan** (`docs/ai-accelerator-labs-plan.md`)
- **Runtime test matrix for each lab** (`docs/runtime-tests.md`)

---

## Repository layout

- `docs/from-scratch.md` — full setup instructions (RDMA enablement, conda env, hostfile, troubleshooting)
- `docs/ai-accelerator-labs-plan.md` — PR-by-PR lab roadmap, status tracker, acceptance checks, and future test plan
- `docs/runtime-tests.md` — per-lab runtime test commands, expected results, hardware tiers, and result template
- `docs/control-plane.md` — rank0 HTTP and worker TCP control-plane walkthrough
- `docs/runbook.md` — cluster readiness, serving, load-test, and troubleshooting runbook
- `docs/student-progress.md` — copyable worksheet for lab completion and runtime evidence
- `labs/`
  - `01-hostfile-and-rdma.md` — first hands-on lab for JACCL hostfiles and RDMA topology
  - `02-model-sync.md` — verifies the same MLX model path exists on every Mac node
  - `03-benchmark-scaling.md` — compares 1-node, 2-node, and 4-node tokens/sec
  - `04-rank0-worker-control-plane.md` — traces one API request through rank0 and worker ranks
  - `05-openai-api-serving.md` — verifies rank0 OpenAI-compatible endpoints and cluster-aware health
  - `06-queue-backpressure.md` — load-tests queue limits and `429` behavior
  - `07-worker-failure.md` — injects worker failures and verifies bounded errors
  - `08-streaming.md` — validates SSE streaming chunks and final `[DONE]`
  - `09-observability.md` — inspects structured request logs for timing, tokens, and worker state
  - `10-capacity-planning.md` — turns benchmark and load-test results into capacity guidance
- `hostfiles/`
  - `hosts.json.example` — template hostfile (copy to `hosts.json` and edit)
- `server/`
  - `openai_cluster_server.py` — OpenAI-compatible server (queue + backpressure)
  - `health_status.py` — cluster-aware health payload helper
  - `worker_control.py` — worker rank state and control-plane error helpers
  - `observability.py` — structured request log helper
- `scripts/`
  - `verify_cluster.sh` — SSH + RDMA device checks
  - `verify_model_sync.sh` — checks that `MODEL_DIR` exists on every configured host
  - `validate_hostfile.py` — static JACCL hostfile validator
  - `run_benchmark_matrix.sh` — runs benchmark comparisons across available hostfiles
  - `load_test_openai_api.py` — concurrent HTTP load tester for the rank0 API
  - `test_streaming.py` — SSE streaming validator for chat and text completions
  - `run_static_checks.sh` — local non-hardware verification wrapper
  - `run_api_smoke.sh` — API smoke-test wrapper for a running rank0 server
  - `jaccl_tps_bench.py` — distributed tokens/sec benchmark (prints tokens/sec)
  - `run_openai_cluster_server.sh` — starts the server via `mlx.launch`
  - `stop_openai_cluster_server.sh` — stops the server on all nodes

---

## Quickstart

### 1) Follow the full setup guide

Read:

- `docs/from-scratch.md`

### 2) Create your hostfile

Copy the template:

```bash
cp hostfiles/hosts.json.example hostfiles/hosts.json
```

Edit `hostfiles/hosts.json`:

- set your `ssh` hostnames
- set rank 0 `"ips": ["<RANK0_LAN_IP>"]` (Ethernet recommended)
- confirm the `rdma` matrix matches your cabling

> `hostfiles/hosts.json` is ignored by git.

### 3) Verify the cluster is reachable + RDMA is enabled

```bash
./scripts/verify_cluster.sh
```

Or specify a different hostfile (e.g., for a 2-node cluster):

```bash
HOSTFILE=hostfiles/hosts-2node.json ./scripts/verify_cluster.sh
```

### 4) Run a distributed tokens/sec benchmark

```bash
# Replace <MODEL_PATH> with your actual model path, e.g. ~/models_mlx/Qwen3-4B
mlx.launch --backend jaccl \
  --hostfile hostfiles/hosts.json \
  --env MLX_METAL_FAST_SYNCH=1 \
  --env HF_HUB_OFFLINE=1 \
  --env TRANSFORMERS_OFFLINE=1 -- \
  python scripts/jaccl_tps_bench.py \
  --model <MODEL_PATH> \
  --prompt "Write 5 sentences about Thunderbolt RDMA." \
  --max-tokens 256
```

Rank 0 prints:

- `prompt_tokens`, `gen_tokens`, `seconds`, `tokens_per_sec`

### 5) Start the OpenAI-compatible server (rank 0 HTTP)

```bash
# Replace <MODEL_PATH> with your actual model path
MODEL_DIR=<MODEL_PATH> ./scripts/run_openai_cluster_server.sh
```

Or specify a different hostfile (e.g., for a 2-node cluster):

```bash
MODEL_DIR=<MODEL_PATH> HOSTFILE=hostfiles/hosts-2node.json ./scripts/run_openai_cluster_server.sh
```

Test:

```bash
curl -s http://<rank0-host>:8080/v1/models

curl -s http://<rank0-host>:8080/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "<MODEL_ID>",
    "messages": [{"role":"user","content":"hello"}],
    "max_tokens": 64
  }'

curl -s http://<rank0-host>:8080/v1/completions \
  -H 'Content-Type: application/json' \
  -d '{
    "model": "<MODEL_ID>",
    "prompt": "Write 5 sentences about Thunderbolt RDMA.",
    "max_tokens": 128
  }'
```

Stop:

```bash
./scripts/stop_openai_cluster_server.sh
```

### Server configuration

The server script accepts these environment variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `MODEL_DIR` | (required) | Path to the MLX model directory |
| `HOSTFILE` | `hostfiles/hosts.json` | Path to cluster hostfile |
| `MODEL_ID` | basename of `MODEL_DIR` | Model identifier for API responses |
| `ENV_NAME` | `mlxjccl` | Conda environment name |
| `HTTP_HOST` | `0.0.0.0` | HTTP server bind address |
| `HTTP_PORT` | `8080` | HTTP server port |
| `CTRL_HOST` | auto-detect | Coordinator IP (rank0 LAN IP) |
| `CTRL_PORT` | `18080` | Coordinator port |
| `QUEUE_MAX` | `8` | Max queued requests |
| `REQ_TIMEOUT` | `120` | Request timeout in seconds |
| `WORKER_TIMEOUT` | `REQ_TIMEOUT` | Timeout while waiting for worker ranks to finish a request |

### MLX environment variables

These environment variables are passed to all nodes via `mlx.launch --env`:

| Variable | Description |
|----------|-------------|
| `MLX_METAL_FAST_SYNCH=1` | **Critical for performance.** Enables fast Metal synchronization. Without this, you may see 5-6x slower inference speeds. |
| `HF_HUB_OFFLINE=1` | **Prevents automatic model downloads.** See below. |
| `TRANSFORMERS_OFFLINE=1` | **Prevents automatic model downloads.** See below. |

#### Why use offline mode?

The `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` flags prevent HuggingFace from automatically downloading models. This is important for distributed clusters because:

1. **All nodes would download simultaneously** — wasteful and slow
2. **Nodes may have different network access** — some might fail while others succeed
3. **Race conditions** — nodes may end up with inconsistent model states
4. **Unpredictable startup times** — downloading large models can take a long time

**Best practice:** Download models to a visible directory on rank0, then sync to all nodes:

```bash
# 1. Download to a local directory on rank0
huggingface-cli download mlx-community/Qwen3-4B-Instruct-2507-4bit \
  --local-dir ~/models_mlx/Qwen3-4B-Instruct-2507-4bit

# 2. Sync to other nodes
# Note: Use literal paths to avoid zsh parsing issues with host:path syntax
ssh node2.local "mkdir -p ~/models_mlx"
rsync -avz -e ssh ~/models_mlx/Qwen3-4B-Instruct-2507-4bit/ node2.local:/Users/yourusername/models_mlx/Qwen3-4B-Instruct-2507-4bit/

# Repeat for each additional node (node3.local, node4.local, etc.)
```

**Tip:** For large models (100GB+), copying via an external SSD is much faster than rsync over the network.

---

## Notes

- `mlx_lm.server` is single-host; this repo's server runs rank0 HTTP while all ranks participate in sharded compute.
- For 4 nodes, JACCL requires a **fully connected Thunderbolt mesh** (6 cables).
- RDMA must be enabled in **macOS Recovery** (`rdma_ctl enable`) and verified via `ibv_devices`.

---

## License

MIT
