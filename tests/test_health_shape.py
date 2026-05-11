from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
HEALTH_STATUS_PATH = REPO_ROOT / "server" / "health_status.py"

spec = importlib.util.spec_from_file_location("health_status", HEALTH_STATUS_PATH)
health_status = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = health_status
spec.loader.exec_module(health_status)


class HealthShapeTests(unittest.TestCase):
    def build(self, *, world_size: int, connected_worker_ranks: list[int]):
        return health_status.build_health_payload(
            rank=0,
            world_size=world_size,
            model="test-model",
            queue_size=2,
            queue_max=8,
            connected_worker_ranks=connected_worker_ranks,
            http_host="0.0.0.0",
            http_port=8080,
            ctrl_host="192.168.0.10",
            ctrl_port=18080,
        )

    def test_single_rank_health_is_ok(self) -> None:
        payload = self.build(world_size=1, connected_worker_ranks=[])

        self.assertTrue(payload["ok"])
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["workers_expected"], 0)
        self.assertEqual(payload["workers_connected"], 0)
        self.assertEqual(payload["expected_worker_ranks"], [])
        self.assertEqual(payload["missing_worker_ranks"], [])

    def test_all_workers_connected_health_is_ok(self) -> None:
        payload = self.build(world_size=4, connected_worker_ranks=[3, 1, 2])

        self.assertTrue(payload["ok"])
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["workers_expected"], 3)
        self.assertEqual(payload["workers_connected"], 3)
        self.assertEqual(payload["expected_worker_ranks"], [1, 2, 3])
        self.assertEqual(payload["connected_worker_ranks"], [1, 2, 3])
        self.assertEqual(payload["missing_worker_ranks"], [])

    def test_missing_worker_marks_health_degraded(self) -> None:
        payload = self.build(world_size=4, connected_worker_ranks=[1, 3])

        self.assertFalse(payload["ok"])
        self.assertEqual(payload["status"], "degraded")
        self.assertEqual(payload["workers_expected"], 3)
        self.assertEqual(payload["workers_connected"], 2)
        self.assertEqual(payload["missing_worker_ranks"], [2])

    def test_unexpected_worker_is_reported(self) -> None:
        payload = self.build(world_size=2, connected_worker_ranks=[1, 4])

        self.assertTrue(payload["ok"])
        self.assertEqual(payload["workers_connected"], 1)
        self.assertEqual(payload["unexpected_worker_ranks"], [4])

    def test_existing_top_level_fields_remain(self) -> None:
        payload = self.build(world_size=2, connected_worker_ranks=[1])

        for key in ["ok", "world_size", "rank", "model", "queue_max", "queue_size"]:
            self.assertIn(key, payload)

    def test_ports_are_reported(self) -> None:
        payload = self.build(world_size=2, connected_worker_ranks=[1])

        self.assertEqual(payload["http"], {"host": "0.0.0.0", "port": 8080})
        self.assertEqual(payload["control_plane"], {"host": "192.168.0.10", "port": 18080})


if __name__ == "__main__":
    unittest.main()
