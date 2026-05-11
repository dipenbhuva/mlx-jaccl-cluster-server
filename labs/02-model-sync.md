# Lab 02: Model Sync Across Mac Nodes

In this lab, students verify that every Mac in the cluster has the same MLX
model available at the same filesystem path before launching distributed
inference.

This matters because `mlx.launch --backend jaccl` starts the same Python
program on every rank. The server reads `MODEL_DIR` on every node, so a missing
or mismatched model path can fail startup or make debugging look like a JACCL
problem when the real issue is file placement.

## Learning Goals

- Understand why each rank needs the same `MODEL_DIR`.
- Verify model placement before running benchmarks or the API server.
- Practice syncing a model from rank0 to worker Macs.
- Record model readiness as a runtime test result.

## Repo Files

- `scripts/verify_model_sync.sh`
- `scripts/run_openai_cluster_server.sh`
- `scripts/jaccl_tps_bench.py`
- `hostfiles/hosts-2node.json`
- `docs/runtime-tests.md`

## Hardware Needed

| Path | Hardware |
| --- | --- |
| Static script check | Local checkout only |
| 1-node model check | One Mac with local model path |
| 2-node model check | Two Macs with SSH and the same model path |
| 4-node model check | Four Macs with SSH and the same model path |

## Step 1: Choose A Model Path

Pick one absolute model path that will exist on every Mac.

Example:

```bash
export MODEL_DIR=/Users/yourusername/models_mlx/Qwen3-4B-Instruct-2507-4bit
```

Do not use different paths per machine. The launcher passes one `MODEL_DIR` to
every rank.

## Step 2: Download The Model On Rank0

Example:

```bash
huggingface-cli download mlx-community/Qwen3-4B-Instruct-2507-4bit \
  --local-dir "$MODEL_DIR"
```

The repo's launch scripts set `HF_HUB_OFFLINE=1` and
`TRANSFORMERS_OFFLINE=1`, so runtime jobs expect the model to already exist
locally.

## Step 3: Sync The Model To Worker Macs

Create the parent directory on a worker:

```bash
ssh macstudio2.local "mkdir -p /Users/yourusername/models_mlx"
```

Sync the model:

```bash
rsync -avz -e ssh "$MODEL_DIR/" \
  macstudio2.local:/Users/yourusername/models_mlx/Qwen3-4B-Instruct-2507-4bit/
```

Repeat for each worker Mac in the hostfile.

## Step 4: Verify Model Sync

For the default local hostfile:

```bash
MODEL_DIR="$MODEL_DIR" ./scripts/verify_model_sync.sh
```

For the checked-in 2-node example:

```bash
MODEL_DIR="$MODEL_DIR" HOSTFILE=hostfiles/hosts-2node.json ./scripts/verify_model_sync.sh
```

Expected output:

```text
Verifying MODEL_DIR on cluster hosts
Model: /Users/yourusername/models_mlx/Qwen3-4B-Instruct-2507-4bit
Hosts: macstudio1.local macstudio2.local

### macstudio1.local: OK
### macstudio2.local: OK
```

Any `MISSING` result must be fixed before running distributed benchmarks or the
OpenAI-compatible server.

## Step 5: Prove The Failure Modes

Run the checker with a path that should not exist:

```bash
MODEL_DIR=/path/that/does/not/exist HOSTFILE=hostfiles/hosts-2node.json ./scripts/verify_model_sync.sh
```

Expected:

- the script exits nonzero
- output says `MODEL_DIR` does not exist on this machine
- students can explain why the cluster server should not be launched yet

To simulate a remote-only miss, create a local temporary model directory that
does not exist on worker Macs:

```bash
TMP_MODEL_DIR="$(mktemp -d)"
MODEL_DIR="$TMP_MODEL_DIR" HOSTFILE=hostfiles/hosts-2node.json ./scripts/verify_model_sync.sh
```

Expected:

- rank0 may print `OK`
- workers without that same path print `MISSING`
- the script exits nonzero
- students can explain why the cluster server should not be launched yet

## Runtime Test Record

Use this format when recording cluster results:

```markdown
## Runtime Test Result

- Lab: LAB-02 Model Sync Across Mac Nodes
- Test id: RT-02.1
- Date:
- Operator:
- Model:
- Hostfile:
- World size:
- Mac hardware:
- Command: MODEL_DIR="$MODEL_DIR" HOSTFILE="$HOSTFILE" ./scripts/verify_model_sync.sh
- Expected: every host prints OK
- Actual:
- Result: PASS | FAIL | BLOCKED
- Notes:
```

## Completion Checklist

- `MODEL_DIR` is an absolute path.
- `MODEL_DIR` exists on rank0.
- `MODEL_DIR` exists at the same path on every worker.
- `scripts/verify_model_sync.sh` prints `OK` for every host.
- A missing model path produces a nonzero exit code.
- Runtime test results are recorded using the template above.
