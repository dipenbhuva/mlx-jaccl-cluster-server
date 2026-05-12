# Student Progress Worksheet

Use this worksheet to track one student's or one team's progress through the
Mac MLX/JACCL cluster labs. Keep the main lab docs unchanged; copy this file
for each cohort, team, or run.

Suggested copy:

```bash
cp docs/student-progress.md docs/student-progress-team-N.md
```

## Team

- Team:
- Operator:
- Date started:
- Mac cluster:
- Model:
- Model path:

## Environment

```bash
export MODEL_DIR=
export HOSTFILE=
export RANK0_HOST=
export HTTP_PORT=8080
```

## Static Checks

Command:

```bash
./scripts/run_static_checks.sh
```

Result:

- Status: PASS | FAIL | BLOCKED
- Notes:

## Lab Checklist

| Lab | Topic | Status | Runtime test evidence |
| --- | --- | --- | --- |
| LAB-01 | Hostfile and RDMA topology | Not started |  |
| LAB-02 | Model sync | Not started |  |
| LAB-03 | Benchmark scaling | Not started |  |
| LAB-04 | Rank0 and worker control plane | Not started |  |
| LAB-05 | OpenAI-compatible API serving | Not started |  |
| LAB-06 | Queue backpressure | Not started |  |
| LAB-07 | Worker failure injection | Not started |  |
| LAB-08 | Streaming | Not started |  |
| LAB-09 | Observability | Not started |  |
| LAB-10 | Capacity planning | Not started |  |

Status values:

- Not started
- In progress
- PASS
- FAIL
- BLOCKED

## Runtime Evidence

Paste one record per runtime test. Use the test ids from `docs/runtime-tests.md`.

```markdown
## Runtime Test Result

- Lab:
- Test id:
- Date:
- Operator:
- Model:
- Hostfile:
- World size:
- Mac hardware:
- Command:
- Expected:
- Actual:
- Result: PASS | FAIL | BLOCKED
- Notes:
```

## Benchmark Summary

| Hostfile | World size | Prompt tokens | Generated tokens | Seconds | Tokens/sec |
| --- | ---: | ---: | ---: | ---: | ---: |
|  |  |  |  |  |  |

## API Load Summary

| Concurrency | Requests | Success | 429 | Errors | p50 sec | p95 sec |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 |  |  |  |  |  |  |
| 2 |  |  |  |  |  |  |
| 4 |  |  |  |  |  |  |

## Final Capacity Recommendation

- Recommended world size:
- Recommended `QUEUE_MAX`:
- Recommended `REQ_TIMEOUT`:
- Recommended `WORKER_TIMEOUT`:
- Maximum recommended concurrency:
- Primary bottleneck:
- Operational risk:
- Next experiment:

## Completion Sign-Off

- Student/team:
- Reviewer:
- Date:
- Result: PASS | FAIL | INCOMPLETE
- Notes:
