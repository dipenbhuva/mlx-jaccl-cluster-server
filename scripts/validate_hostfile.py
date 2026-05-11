#!/usr/bin/env python3
"""Validate an MLX JACCL hostfile before launching cluster jobs."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class ValidationResult:
    path: Path
    host_count: int
    errors: list[str]

    @property
    def ok(self) -> bool:
        return not self.errors


def _is_nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _load_json(path: Path) -> tuple[Any | None, list[str]]:
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f), []
    except FileNotFoundError:
        return None, [f"{path}: file not found"]
    except json.JSONDecodeError as exc:
        return None, [f"{path}: invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"]
    except OSError as exc:
        return None, [f"{path}: could not read file: {exc}"]


def validate_hostfile(path: str | Path) -> ValidationResult:
    hostfile = Path(path)
    data, load_errors = _load_json(hostfile)
    if load_errors:
        return ValidationResult(path=hostfile, host_count=0, errors=load_errors)

    errors: list[str] = []
    if not isinstance(data, list):
        return ValidationResult(
            path=hostfile,
            host_count=0,
            errors=["top-level JSON value must be a non-empty list of host objects"],
        )
    if not data:
        return ValidationResult(
            path=hostfile,
            host_count=0,
            errors=["host list must not be empty"],
        )

    host_count = len(data)
    seen_ssh: set[str] = set()

    for rank, host in enumerate(data):
        prefix = f"hosts[{rank}]"
        if not isinstance(host, dict):
            errors.append(f"{prefix}: host entry must be an object")
            continue

        ssh = host.get("ssh")
        if not _is_nonempty_string(ssh):
            errors.append(f"{prefix}.ssh: must be a non-empty string")
        elif ssh in seen_ssh:
            errors.append(f"{prefix}.ssh: duplicate host {ssh!r}")
        else:
            seen_ssh.add(ssh)

        ips = host.get("ips")
        if not isinstance(ips, list):
            errors.append(f"{prefix}.ips: must be a list")
        else:
            for ip_index, ip in enumerate(ips):
                if not _is_nonempty_string(ip):
                    errors.append(f"{prefix}.ips[{ip_index}]: must be a non-empty string")
            if rank == 0 and not ips:
                errors.append("hosts[0].ips: rank0 must include at least one coordinator IP")

        rdma = host.get("rdma")
        if not isinstance(rdma, list):
            errors.append(f"{prefix}.rdma: must be a list with {host_count} entries")
            continue
        if len(rdma) != host_count:
            errors.append(f"{prefix}.rdma: expected {host_count} entries, found {len(rdma)}")
            continue

        for peer_rank, device in enumerate(rdma):
            entry = f"{prefix}.rdma[{peer_rank}]"
            if peer_rank == rank:
                if device is not None:
                    errors.append(f"{entry}: diagonal entry must be null")
            elif not _is_nonempty_string(device):
                errors.append(f"{entry}: must name the RDMA interface for peer rank {peer_rank}")

    return ValidationResult(path=hostfile, host_count=host_count, errors=errors)


def _print_result(result: ValidationResult) -> None:
    if result.ok:
        print(f"{result.path}: OK ({result.host_count} host{'s' if result.host_count != 1 else ''})")
        return

    print(f"{result.path}: FAIL")
    for error in result.errors:
        print(f"  - {error}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hostfiles", nargs="+", help="Path(s) to JACCL hostfile JSON")
    args = parser.parse_args(argv)

    exit_code = 0
    for hostfile in args.hostfiles:
        result = validate_hostfile(hostfile)
        _print_result(result)
        if not result.ok:
            exit_code = 1

    return exit_code


if __name__ == "__main__":
    sys.exit(main())
