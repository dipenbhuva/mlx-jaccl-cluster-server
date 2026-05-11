# Benchmark Result Template

Use this template when recording `scripts/run_benchmark_matrix.sh` results.

## Cluster

- Date:
- Operator:
- Model:
- Model path:
- Prompt:
- Max tokens:
- MLX version:
- mlx-lm version:
- Transformers version:

## Hardware

| Rank | Host | Mac model | Chip | Unified memory | macOS | RDMA devices |
| ---: | --- | --- | --- | ---: | --- | --- |
| 0 |  |  |  |  |  |  |
| 1 |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |

## Hostfiles Tested

| Hostfile | World size | Notes |
| --- | ---: | --- |
| `hostfiles/hosts-1node.json` | 1 |  |
| `hostfiles/hosts-2node.json` | 2 |  |
| `hostfiles/hosts.json` | 4 |  |

## Results

| Hostfile | World size | Prompt tokens | Generated tokens | Seconds | Tokens/sec | Pass/Fail |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
|  |  |  |  |  |  |  |

## Analysis

- Best throughput:
- Worst throughput:
- Scaling from 1 node to 2 nodes:
- Scaling from 2 nodes to 4 nodes:
- Observed bottleneck:
- Recommended next test:

## Runtime Test Result

- Lab: LAB-03 Benchmark Scaling
- Test id:
- Command:
- Expected:
- Actual:
- Result: PASS | FAIL | BLOCKED
- Notes:
