"""Structured log helpers for cluster request observability."""

from __future__ import annotations

import json
import time
from typing import Any


def _round_seconds(value: float | None) -> float | None:
    if value is None:
        return None
    return round(value, 3)


def build_request_log(
    *,
    request_id: str,
    model: str,
    kind: str,
    stream: bool,
    status: str,
    world_size: int,
    connected_workers: int,
    queue_wait_seconds: float | None,
    generation_seconds: float | None,
    prompt_tokens: int | None,
    completion_tokens: int | None,
    error: str | None = None,
) -> dict[str, Any]:
    total_tokens = None
    if prompt_tokens is not None and completion_tokens is not None:
        total_tokens = prompt_tokens + completion_tokens

    tokens_per_sec = None
    if completion_tokens is not None and generation_seconds and generation_seconds > 0:
        tokens_per_sec = round(completion_tokens / generation_seconds, 3)

    record: dict[str, Any] = {
        "event": "cluster_request",
        "created": int(time.time()),
        "request_id": request_id,
        "model": model,
        "kind": kind,
        "stream": stream,
        "status": status,
        "world_size": world_size,
        "connected_workers": connected_workers,
        "queue_wait_seconds": _round_seconds(queue_wait_seconds),
        "generation_seconds": _round_seconds(generation_seconds),
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "tokens_per_sec": tokens_per_sec,
    }

    if error:
        record["error"] = error

    return record


def emit_json_log(record: dict[str, Any]) -> None:
    print(json.dumps(record, sort_keys=True), flush=True)
