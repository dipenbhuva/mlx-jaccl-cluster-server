from __future__ import annotations

import contextlib
import importlib.util
import io
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
STREAMING_PATH = REPO_ROOT / "scripts" / "test_streaming.py"

spec = importlib.util.spec_from_file_location("test_streaming_script", STREAMING_PATH)
streaming = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = streaming
spec.loader.exec_module(streaming)


class StreamingParserTests(unittest.TestCase):
    def test_parse_sse_events(self) -> None:
        lines = [
            'data: {"object":"chat.completion.chunk"}\n',
            "\n",
            "data: [DONE]\n",
            "\n",
        ]

        self.assertEqual(
            streaming.parse_sse_events(lines),
            ['{"object":"chat.completion.chunk"}', "[DONE]"],
        )

    def test_parse_ignores_comments(self) -> None:
        lines = [
            ": keepalive\n",
            'data: {"x":1}\n',
            "\n",
        ]

        self.assertEqual(streaming.parse_sse_events(lines), ['{"x":1}'])

    def test_parse_multiline_data_event(self) -> None:
        lines = [
            "data: first\n",
            "data: second\n",
            "\n",
        ]

        self.assertEqual(streaming.parse_sse_events(lines), ["first\nsecond"])

    def test_parse_args_rejects_invalid_min_chunks(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                streaming.parse_args(["--min-chunks", "0"])


if __name__ == "__main__":
    unittest.main()
