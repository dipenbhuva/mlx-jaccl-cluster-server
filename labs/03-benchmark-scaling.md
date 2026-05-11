# Lab 03: Benchmark Scaling

In this lab, students measure how the same MLX model performs on different
Mac cluster sizes. The goal is to compare 1-node, 2-node, and 4-node
`mlx.launch --backend jaccl` runs using the same prompt, model path, and
generated token count.

The output is not just a speed number. Students should learn to explain why
throughput changes with world size, model size, RDMA topology, prompt length,
and generated token count.

## Learning Goals

- Run the distributed tokens/sec benchmark from this repo.
- Compare benchmark results across hostfiles.
- Capture reproducible benchmark metadata.
- Identify when adding nodes improves throughput and when it does not.

## Repo Files

- `scripts/jaccl_tps_bench.py`
- `scripts/run_benchmark_matrix.sh`
- `scripts/validate_hostfile.py`
- `hostfiles/hosts-1node.json`
- `hostfiles/hosts-2node.json`
- `hostfiles/hosts.json`
- `docs/benchmark-template.md`
- `docs/runtime-tests.md`

## Hardware Needed

| Path | Hardware |
| --- | --- |
| Dry run | Local checkout only |
| 1-node benchmark | One Mac with local MLX model |
| 2-node benchmark | Two Macs, SSH, RDMA, same `MODEL_DIR` |
| 4-node benchmark | Four Macs, full Thunderbolt mesh, same `MODEL_DIR` |

## Step 1: Verify Prerequisites

Run:

```bash
python3 scripts/validate_hostfile.py hostfiles/hosts-1node.json hostfiles/hosts-2node.json
MODEL_DIR="$MODEL_DIR" HOSTFILE=hostfiles/hosts-2node.json ./scripts/verify_model_sync.sh
```

For a 4-node run, also validate your local hostfile:

```bash
python3 scripts/validate_hostfile.py hostfiles/hosts.json
MODEL_DIR="$MODEL_DIR" HOSTFILE=hostfiles/hosts.json ./scripts/verify_model_sync.sh
```

## Step 2: Dry-Run The Benchmark Matrix

Dry run prints the commands and writes a report without launching MLX.

```bash
DRY_RUN=1 MODEL_DIR=/path/to/model ./scripts/run_benchmark_matrix.sh
```

Expected:

- checked-in hostfiles are included
- missing `hostfiles/hosts.json` is skipped with a clear message
- a timestamped report is written under `benchmarks/`

## Step 3: Run A Single-Node Benchmark

```bash
MODEL_DIR="$MODEL_DIR" \
HOSTFILES="hostfiles/hosts-1node.json" \
./scripts/run_benchmark_matrix.sh
```

Expected:

- rank0 prints `world_size=1`
- report includes `prompt_tokens`, `gen_tokens`, `seconds`, and `tokens_per_sec`

## Step 4: Run A Two-Node Benchmark

```bash
MODEL_DIR="$MODEL_DIR" \
HOSTFILES="hostfiles/hosts-2node.json" \
./scripts/run_benchmark_matrix.sh
```

Expected:

- rank0 prints `world_size=2`
- report includes the same fields as the 1-node benchmark
- students can compare tokens/sec between 1 and 2 nodes

## Step 5: Run The Full Matrix

When `hostfiles/hosts.json` exists for the real cluster:

```bash
MODEL_DIR="$MODEL_DIR" ./scripts/run_benchmark_matrix.sh
```

The default matrix attempts:

- `hostfiles/hosts-1node.json`
- `hostfiles/hosts-2node.json`
- `hostfiles/hosts.json`

Missing hostfiles are skipped, so the same command works on partial lab setups.

## Step 6: Analyze Results

Copy the relevant report values into `docs/benchmark-template.md` or a class
worksheet.

Answer these questions:

- Which world size produced the best tokens/sec?
- Did throughput improve from 1 node to 2 nodes?
- Did throughput improve from 2 nodes to 4 nodes?
- Was any run slower than expected?
- Was the bottleneck likely model loading, generation, RDMA, or queueing?
- What should be tested next: longer prompts, more output tokens, another model, or another hostfile?

## Runtime Test Record

Use this format when recording cluster results:

```markdown
## Runtime Test Result

- Lab: LAB-03 Benchmark Scaling
- Test id: RT-03.2
- Date:
- Operator:
- Model:
- Hostfile:
- World size:
- Mac hardware:
- Command: MODEL_DIR="$MODEL_DIR" HOSTFILES="hostfiles/hosts-2node.json" ./scripts/run_benchmark_matrix.sh
- Expected: report includes world_size=2 and tokens_per_sec
- Actual:
- Result: PASS | FAIL | BLOCKED
- Notes:
```

## Completion Checklist

- Dry-run mode writes a report without launching MLX.
- 1-node benchmark result is recorded when hardware is available.
- 2-node benchmark result is recorded when hardware is available.
- 4-node benchmark result is recorded when hardware is available.
- Results include prompt tokens, generated tokens, seconds, and tokens/sec.
- Students write a short scaling analysis from the numbers.
