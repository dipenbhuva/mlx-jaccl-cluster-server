#!/usr/bin/env python3
"""Small load tester for the repo's rank0 OpenAI-compatible API."""

from __future__ import annotations

import argparse
import json
import math
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Any


@dataclass
class RequestResult:
    status: int
    latency_seconds: float
    ok: bool
    error: str = ""


def percentile(values: list[float], percent: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, math.ceil((percent / 100.0) * len(ordered)) - 1)
    return ordered[min(index, len(ordered) - 1)]


def summarize_results(results: list[RequestResult]) -> dict[str, Any]:
    status_counts: dict[int, int] = {}
    for result in results:
        status_counts[result.status] = status_counts.get(result.status, 0) + 1

    latencies = [result.latency_seconds for result in results]
    success_count = sum(1 for result in results if result.ok)

    return {
        "requests": len(results),
        "success_count": success_count,
        "error_count": len(results) - success_count,
        "status_counts": dict(sorted(status_counts.items())),
        "count_429": status_counts.get(429, 0),
        "latency_seconds_p50": percentile(latencies, 50),
        "latency_seconds_p95": percentile(latencies, 95),
    }


def _request_payload(args: argparse.Namespace) -> dict[str, Any]:
    if args.endpoint == "chat":
        payload: dict[str, Any] = {
            "messages": [{"role": "user", "content": args.prompt}],
            "max_tokens": args.max_tokens,
        }
    else:
        payload = {
            "prompt": args.prompt,
            "max_tokens": args.max_tokens,
        }

    if args.model:
        payload["model"] = args.model
    return payload


def _request_path(endpoint: str) -> str:
    if endpoint == "chat":
        return "/v1/chat/completions"
    if endpoint == "completions":
        return "/v1/completions"
    raise ValueError(f"unsupported endpoint: {endpoint}")


def send_request(args: argparse.Namespace) -> RequestResult:
    url = args.url.rstrip("/") + _request_path(args.endpoint)
    data = json.dumps(_request_payload(args)).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    start = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=args.timeout) as response:
            response.read()
            latency = time.perf_counter() - start
            return RequestResult(status=response.status, latency_seconds=latency, ok=200 <= response.status < 300)
    except urllib.error.HTTPError as exc:
        exc.read()
        latency = time.perf_counter() - start
        return RequestResult(status=exc.code, latency_seconds=latency, ok=False, error=str(exc))
    except Exception as exc:
        latency = time.perf_counter() - start
        return RequestResult(status=0, latency_seconds=latency, ok=False, error=str(exc))


def run_load_test(args: argparse.Namespace) -> list[RequestResult]:
    results: list[RequestResult] = []
    with ThreadPoolExecutor(max_workers=args.concurrency) as executor:
        futures = [executor.submit(send_request, args) for _ in range(args.requests)]
        for index, future in enumerate(as_completed(futures), start=1):
            result = future.result()
            results.append(result)
            print(
                f"[{index}/{args.requests}] status={result.status} "
                f"latency={result.latency_seconds:.3f}s"
            )
    return results


def _format_seconds(value: float | None) -> str:
    if value is None:
        return "-"
    return f"{value:.3f}"


def print_summary(summary: dict[str, Any]) -> None:
    print()
    print("Summary")
    print(f"requests={summary['requests']}")
    print(f"success_count={summary['success_count']}")
    print(f"error_count={summary['error_count']}")
    print(f"count_429={summary['count_429']}")
    print(f"latency_seconds_p50={_format_seconds(summary['latency_seconds_p50'])}")
    print(f"latency_seconds_p95={_format_seconds(summary['latency_seconds_p95'])}")
    print(f"status_counts={summary['status_counts']}")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8080", help="Base URL for rank0 HTTP server")
    parser.add_argument("--endpoint", choices=["chat", "completions"], default="chat")
    parser.add_argument("--concurrency", type=int, default=2)
    parser.add_argument("--requests", type=int, default=4)
    parser.add_argument("--max-tokens", type=int, default=64)
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--prompt", default="Explain Thunderbolt RDMA in one sentence.")
    parser.add_argument("--model", default="")
    parser.add_argument("--json-out", default="", help="Optional path to write summary JSON")
    args = parser.parse_args(argv)

    if args.concurrency < 1:
        parser.error("--concurrency must be >= 1")
    if args.requests < 1:
        parser.error("--requests must be >= 1")
    if args.max_tokens < 1:
        parser.error("--max-tokens must be >= 1")
    if args.timeout <= 0:
        parser.error("--timeout must be > 0")

    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    results = run_load_test(args)
    summary = summarize_results(results)
    print_summary(summary)

    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, sort_keys=True)
            f.write("\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
