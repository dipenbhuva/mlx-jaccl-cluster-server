# Lab 01: Hostfile And RDMA Topology

In this lab, students turn the physical Mac cluster into a valid JACCL
hostfile and verify that every node can be reached over SSH and RDMA.

This lab is the foundation for every later benchmark and serving exercise. If
the hostfile does not match the actual Thunderbolt cabling, `mlx.launch
--backend jaccl` jobs can fail, hang, or produce misleading performance data.

## Learning Goals

- Understand how hostfile rank order maps to Mac machines.
- Understand how the `rdma` matrix maps to Thunderbolt links.
- Validate hostfiles before running distributed jobs.
- Verify SSH and RDMA devices on the real cluster.

## Repo Files

- `hostfiles/hosts.json.example`
- `hostfiles/hosts-1node.json`
- `hostfiles/hosts-2node.json`
- `scripts/validate_hostfile.py`
- `scripts/verify_cluster.sh`
- `docs/runtime-tests.md`

## Hardware Needed

| Path | Hardware |
| --- | --- |
| Static validation | Local checkout only |
| 1-node validation | One Mac with the MLX environment |
| 2-node runtime validation | Two Macs, SSH, RDMA, one Thunderbolt link |
| 4-node runtime validation | Four Macs, SSH, RDMA, full Thunderbolt mesh |

## Concepts

Each object in the hostfile is one rank. The array index is the rank number.

```json
[
  {
    "ssh": "macstudio1.local",
    "ips": ["192.168.0.36"],
    "rdma": [null, "rdma_en5"]
  },
  {
    "ssh": "macstudio2.local",
    "ips": [],
    "rdma": ["rdma_en5", null]
  }
]
```

For the example above:

- `hosts[0]` is rank 0.
- rank 0 is the coordinator and must have at least one LAN IP in `ips`.
- `hosts[0].rdma[1]` is the RDMA interface rank 0 uses to reach rank 1.
- `hosts[1].rdma[0]` is the RDMA interface rank 1 uses to reach rank 0.
- diagonal entries are `null` because a rank does not connect to itself.

## Step 1: Validate Checked-In Hostfiles

Run:

```bash
python3 scripts/validate_hostfile.py hostfiles/hosts-1node.json
python3 scripts/validate_hostfile.py hostfiles/hosts-2node.json
python3 scripts/validate_hostfile.py hostfiles/hosts.json.example
```

Expected:

```text
hostfiles/hosts-1node.json: OK (1 host)
hostfiles/hosts-2node.json: OK (2 hosts)
hostfiles/hosts.json.example: OK (4 hosts)
```

## Step 2: Create Your Local Hostfile

Copy the template:

```bash
cp hostfiles/hosts.json.example hostfiles/hosts.json
```

Edit `hostfiles/hosts.json`:

- set each `ssh` value to the hostname you use for SSH
- set rank 0 `ips` to the LAN IP all workers can reach
- set each `rdma` entry to the real RDMA interface for that Thunderbolt link

Validate it:

```bash
python3 scripts/validate_hostfile.py hostfiles/hosts.json
```

`hostfiles/hosts.json` is ignored by git, so local cluster details do not need
to be committed.

## Step 3: Verify SSH And RDMA On The Real Cluster

Run:

```bash
HOSTFILE=hostfiles/hosts.json ./scripts/verify_cluster.sh
```

Expected:

- every `ssh` host prints a hostname
- every Mac prints at least one `rdma_en*` device
- missing hosts or missing RDMA devices are fixed before running benchmarks

For the checked-in 2-node example:

```bash
HOSTFILE=hostfiles/hosts-2node.json ./scripts/verify_cluster.sh
```

## Step 4: Run The Automated Validator Tests

Run the standard-library test command:

```bash
python3 -m unittest tests/test_validate_hostfile.py
```

If `pytest` is installed, this should also pass:

```bash
python3 -m pytest tests/test_validate_hostfile.py
```

The tests cover valid hostfiles and common broken hostfiles:

- invalid JSON
- missing `ssh`
- duplicate `ssh`
- rank0 with no coordinator IP
- `rdma` row length mismatch
- non-null diagonal `rdma` entries
- missing peer RDMA interfaces

## Runtime Test Record

Use this format when recording cluster results:

```markdown
## Runtime Test Result

- Lab: LAB-01 Hostfile And RDMA Topology
- Test id: RT-01.3
- Date:
- Operator:
- Hostfile:
- World size:
- Mac hardware:
- Command: HOSTFILE=hostfiles/hosts.json ./scripts/verify_cluster.sh
- Expected: all hosts reachable; all nodes show rdma_en* devices
- Actual:
- Result: PASS | FAIL | BLOCKED
- Notes:
```

## Completion Checklist

- `scripts/validate_hostfile.py` passes for all checked-in hostfiles.
- `python3 -m unittest tests/test_validate_hostfile.py` passes.
- Local `hostfiles/hosts.json` validates.
- `./scripts/verify_cluster.sh` reaches every configured Mac.
- RDMA devices are visible on every configured Mac.
- Runtime test results are recorded using the template above.
