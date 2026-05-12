#!/usr/bin/env python3
"""Validate SSE streaming from the rank0 OpenAI-compatible API."""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from typing import Iterable


def parse_sse_events(lines: Iterable[str]) -> list[str]:
    events: list[str] = []
    data_lines: list[str] = []

    for raw_line in lines:
        line = raw_line.rstrip("\r\n")
        if not line:
            if data_lines:
                events.append("\n".join(data_lines))
                data_lines = []
            continue
        if line.startswith(":"):
            continue
        if line.startswith("data:"):
            data_lines.append(line[5:].lstrip())

    if data_lines:
        events.append("\n".join(data_lines))

    return events


def _request_path(endpoint: str) -> str:
    if endpoint == "chat":
        return "/v1/chat/completions"
    if endpoint == "completions":
        return "/v1/completions"
    raise ValueError(f"unsupported endpoint: {endpoint}")


def _request_payload(args: argparse.Namespace) -> dict:
    if args.endpoint == "chat":
        payload = {
            "stream": True,
            "messages": [{"role": "user", "content": args.prompt}],
            "max_tokens": args.max_tokens,
        }
    else:
        payload = {
            "stream": True,
            "prompt": args.prompt,
            "max_tokens": args.max_tokens,
        }

    if args.model:
        payload["model"] = args.model
    return payload


def run_stream_test(args: argparse.Namespace) -> int:
    url = args.url.rstrip("/") + _request_path(args.endpoint)
    data = json.dumps(_request_payload(args)).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    events: list[str] = []
    try:
        with urllib.request.urlopen(request, timeout=args.timeout) as response:
            data_lines: list[str] = []
            for raw in response:
                line = raw.decode("utf-8", errors="replace")
                if args.echo:
                    print(line, end="")

                stripped = line.rstrip("\r\n")
                if stripped.startswith("data:"):
                    data_lines.append(stripped[5:].lstrip())
                elif not stripped and data_lines:
                    events.append("\n".join(data_lines))
                    data_lines = []

                if events and events[-1] == "[DONE]":
                    break

            if data_lines:
                events.append("\n".join(data_lines))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        print(f"HTTP {exc.code}: {body}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"stream request failed: {exc}", file=sys.stderr)
        return 2

    data_events = [event for event in events if event != "[DONE]"]
    json_events = []
    for event in data_events:
        try:
            json_events.append(json.loads(event))
        except json.JSONDecodeError:
            print(f"non-JSON data event: {event}", file=sys.stderr)
            return 1

    if len(json_events) < args.min_chunks:
        print(f"expected at least {args.min_chunks} JSON chunk(s), got {len(json_events)}", file=sys.stderr)
        return 1

    if not events or events[-1] != "[DONE]":
        print("stream did not finish with data: [DONE]", file=sys.stderr)
        return 1

    expected_object = "chat.completion.chunk" if args.endpoint == "chat" else "text_completion"
    bad_objects = [event.get("object") for event in json_events if event.get("object") != expected_object]
    if bad_objects:
        print(f"unexpected stream object(s): {bad_objects}", file=sys.stderr)
        return 1

    print(f"stream_ok=true chunks={len(json_events)} done=true")
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://localhost:8080", help="Base URL for rank0 HTTP server")
    parser.add_argument("--endpoint", choices=["chat", "completions"], default="chat")
    parser.add_argument("--prompt", default="Explain JACCL in one sentence.")
    parser.add_argument("--max-tokens", type=int, default=64)
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--model", default="")
    parser.add_argument("--min-chunks", type=int, default=1)
    parser.add_argument("--echo", action="store_true", help="Print raw SSE lines while validating")
    args = parser.parse_args(argv)

    if args.max_tokens < 1:
        parser.error("--max-tokens must be >= 1")
    if args.timeout <= 0:
        parser.error("--timeout must be > 0")
    if args.min_chunks < 1:
        parser.error("--min-chunks must be >= 1")
    return args


def main(argv: list[str] | None = None) -> int:
    return run_stream_test(parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
