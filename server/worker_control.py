"""Small helpers for rank0 worker control-plane state."""

from __future__ import annotations

from typing import Iterable


class WorkerControlPlaneError(RuntimeError):
    """Raised when rank0 cannot coordinate all expected worker ranks."""


def expected_worker_ranks(world_size: int) -> list[int]:
    return list(range(1, max(world_size, 0)))


def missing_worker_ranks(world_size: int, connected_worker_ranks: Iterable[int]) -> list[int]:
    connected = set(int(rank) for rank in connected_worker_ranks)
    return [rank for rank in expected_worker_ranks(world_size) if rank not in connected]


def format_rank_list(ranks: Iterable[int]) -> str:
    return ", ".join(str(rank) for rank in sorted(ranks))
