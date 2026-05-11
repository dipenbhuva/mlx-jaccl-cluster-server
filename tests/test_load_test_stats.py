from __future__ import annotations

import importlib.util
import contextlib
import io
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
LOAD_TEST_PATH = REPO_ROOT / "scripts" / "load_test_openai_api.py"

spec = importlib.util.spec_from_file_location("load_test_openai_api", LOAD_TEST_PATH)
load_test = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = load_test
spec.loader.exec_module(load_test)


class LoadTestStatsTests(unittest.TestCase):
    def test_percentile_empty(self) -> None:
        self.assertIsNone(load_test.percentile([], 95))

    def test_percentile_uses_nearest_rank(self) -> None:
        self.assertEqual(load_test.percentile([0.3, 0.1, 0.2], 50), 0.2)
        self.assertEqual(load_test.percentile([0.3, 0.1, 0.2], 95), 0.3)

    def test_summary_counts_statuses(self) -> None:
        results = [
            load_test.RequestResult(status=200, latency_seconds=0.1, ok=True),
            load_test.RequestResult(status=200, latency_seconds=0.2, ok=True),
            load_test.RequestResult(status=429, latency_seconds=0.3, ok=False),
            load_test.RequestResult(status=0, latency_seconds=0.4, ok=False),
        ]

        summary = load_test.summarize_results(results)

        self.assertEqual(summary["requests"], 4)
        self.assertEqual(summary["success_count"], 2)
        self.assertEqual(summary["error_count"], 2)
        self.assertEqual(summary["count_429"], 1)
        self.assertEqual(summary["status_counts"], {0: 1, 200: 2, 429: 1})
        self.assertEqual(summary["latency_seconds_p50"], 0.2)
        self.assertEqual(summary["latency_seconds_p95"], 0.4)

    def test_parse_args_rejects_invalid_concurrency(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                load_test.parse_args(["--concurrency", "0"])


if __name__ == "__main__":
    unittest.main()
