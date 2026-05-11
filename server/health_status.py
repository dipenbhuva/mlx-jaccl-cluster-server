"""Health payload helpers for the cluster server."""

from __future__ import annotations

from typing import Iterable


def build_health_payload(
    *,
    rank: int,
    world_size: int,
    model: str,
    queue_size: int,
    queue_max: int,
    connected_worker_ranks: Iterable[int],
    http_host: str,
    http_port: int,
    ctrl_host: str,
    ctrl_port: int,
) -> dict:
    expected_worker_ranks = list(range(1, max(world_size, 0)))
    connected = sorted(set(int(rank) for rank in connected_worker_ranks))
    missing = [rank for rank in expected_worker_ranks if rank not in connected]
    unexpected = [rank for rank in connected if rank not in expected_worker_ranks]

    status = "ok" if not missing else "degraded"

    return {
        "ok": status == "ok",
        "status": status,
        "world_size": world_size,
        "rank": rank,
        "model": model,
        "queue_max": queue_max,
        "queue_size": queue_size,
        "workers_expected": len(expected_worker_ranks),
        "workers_connected": len([rank for rank in connected if rank in expected_worker_ranks]),
        "expected_worker_ranks": expected_worker_ranks,
        "connected_worker_ranks": connected,
        "missing_worker_ranks": missing,
        "unexpected_worker_ranks": unexpected,
        "http": {
            "host": http_host,
            "port": http_port,
        },
        "control_plane": {
            "host": ctrl_host,
            "port": ctrl_port,
        },
    }
