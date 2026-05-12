from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
WORKER_CONTROL_PATH = REPO_ROOT / "server" / "worker_control.py"

spec = importlib.util.spec_from_file_location("worker_control", WORKER_CONTROL_PATH)
worker_control = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = worker_control
spec.loader.exec_module(worker_control)


class WorkerControlTests(unittest.TestCase):
    def test_expected_worker_ranks_for_single_rank(self) -> None:
        self.assertEqual(worker_control.expected_worker_ranks(1), [])

    def test_expected_worker_ranks_for_cluster(self) -> None:
        self.assertEqual(worker_control.expected_worker_ranks(4), [1, 2, 3])

    def test_missing_worker_ranks(self) -> None:
        self.assertEqual(worker_control.missing_worker_ranks(4, [1, 3]), [2])

    def test_missing_worker_ranks_ignores_unexpected_ranks(self) -> None:
        self.assertEqual(worker_control.missing_worker_ranks(2, [1, 4]), [])

    def test_format_rank_list_sorts_ranks(self) -> None:
        self.assertEqual(worker_control.format_rank_list([3, 1, 2]), "1, 2, 3")


if __name__ == "__main__":
    unittest.main()
