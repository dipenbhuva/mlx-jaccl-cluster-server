from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
OBSERVABILITY_PATH = REPO_ROOT / "server" / "observability.py"

spec = importlib.util.spec_from_file_location("observability", OBSERVABILITY_PATH)
observability = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = observability
spec.loader.exec_module(observability)


class ObservabilityTests(unittest.TestCase):
    def test_build_request_log_success(self) -> None:
        record = observability.build_request_log(
            request_id="chatcmpl-test",
            model="test-model",
            kind="chat",
            stream=False,
            status="ok",
            world_size=2,
            connected_workers=1,
            queue_wait_seconds=0.1234,
            generation_seconds=2.0,
            prompt_tokens=10,
            completion_tokens=20,
        )

        self.assertEqual(record["event"], "cluster_request")
        self.assertEqual(record["request_id"], "chatcmpl-test")
        self.assertEqual(record["queue_wait_seconds"], 0.123)
        self.assertEqual(record["generation_seconds"], 2.0)
        self.assertEqual(record["total_tokens"], 30)
        self.assertEqual(record["tokens_per_sec"], 10.0)
        self.assertNotIn("error", record)

    def test_build_request_log_error(self) -> None:
        record = observability.build_request_log(
            request_id="cmpl-test",
            model="test-model",
            kind="completions",
            stream=True,
            status="error",
            world_size=4,
            connected_workers=2,
            queue_wait_seconds=None,
            generation_seconds=None,
            prompt_tokens=None,
            completion_tokens=None,
            error="worker failed",
        )

        self.assertEqual(record["status"], "error")
        self.assertEqual(record["tokens_per_sec"], None)
        self.assertEqual(record["total_tokens"], None)
        self.assertEqual(record["error"], "worker failed")


if __name__ == "__main__":
    unittest.main()
