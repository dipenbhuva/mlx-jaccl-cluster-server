from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
VALIDATOR_PATH = REPO_ROOT / "scripts" / "validate_hostfile.py"

spec = importlib.util.spec_from_file_location("validate_hostfile", VALIDATOR_PATH)
validate_hostfile_module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = validate_hostfile_module
spec.loader.exec_module(validate_hostfile_module)


def validate_path(path: Path):
    return validate_hostfile_module.validate_hostfile(path)


class ValidateHostfileTests(unittest.TestCase):
    def write_json(self, value) -> Path:
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        with tmp:
            json.dump(value, tmp)
        return Path(tmp.name)

    def write_text(self, value: str) -> Path:
        tmp = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        with tmp:
            tmp.write(value)
        return Path(tmp.name)

    def assert_invalid_contains(self, value, expected: str) -> None:
        path = self.write_json(value)
        try:
            result = validate_path(path)
            self.assertFalse(result.ok)
            self.assertTrue(
                any(expected in error for error in result.errors),
                f"expected {expected!r} in {result.errors!r}",
            )
        finally:
            path.unlink(missing_ok=True)

    def test_checked_in_hostfiles_are_valid(self) -> None:
        for relative_path in [
            "hostfiles/hosts-1node.json",
            "hostfiles/hosts-2node.json",
            "hostfiles/hosts.json.example",
        ]:
            with self.subTest(relative_path=relative_path):
                result = validate_path(REPO_ROOT / relative_path)
                self.assertTrue(result.ok, result.errors)

    def test_rejects_invalid_json(self) -> None:
        path = self.write_text("{not-json")
        try:
            result = validate_path(path)
            self.assertFalse(result.ok)
            self.assertTrue(any("invalid JSON" in error for error in result.errors))
        finally:
            path.unlink(missing_ok=True)

    def test_rejects_missing_ssh(self) -> None:
        self.assert_invalid_contains(
            [{"ips": ["192.168.0.10"], "rdma": [None]}],
            "hosts[0].ssh",
        )

    def test_rejects_duplicate_ssh_hosts(self) -> None:
        self.assert_invalid_contains(
            [
                {"ssh": "node.local", "ips": ["192.168.0.10"], "rdma": [None, "rdma_en5"]},
                {"ssh": "node.local", "ips": [], "rdma": ["rdma_en5", None]},
            ],
            "duplicate host",
        )

    def test_rejects_rank0_with_empty_ips(self) -> None:
        self.assert_invalid_contains(
            [{"ssh": "node1.local", "ips": [], "rdma": [None]}],
            "rank0 must include",
        )

    def test_rejects_rdma_row_length_mismatch(self) -> None:
        self.assert_invalid_contains(
            [
                {"ssh": "node1.local", "ips": ["192.168.0.10"], "rdma": [None]},
                {"ssh": "node2.local", "ips": [], "rdma": ["rdma_en5", None]},
            ],
            "expected 2 entries",
        )

    def test_rejects_non_null_diagonal(self) -> None:
        self.assert_invalid_contains(
            [{"ssh": "node1.local", "ips": ["192.168.0.10"], "rdma": ["rdma_en5"]}],
            "diagonal entry must be null",
        )

    def test_rejects_missing_peer_rdma_device(self) -> None:
        self.assert_invalid_contains(
            [
                {"ssh": "node1.local", "ips": ["192.168.0.10"], "rdma": [None, None]},
                {"ssh": "node2.local", "ips": [], "rdma": ["rdma_en5", None]},
            ],
            "must name the RDMA interface",
        )

    def test_rejects_top_level_object(self) -> None:
        self.assert_invalid_contains(
            {"ssh": "node1.local", "ips": ["192.168.0.10"], "rdma": [None]},
            "top-level JSON value",
        )


if __name__ == "__main__":
    unittest.main()
