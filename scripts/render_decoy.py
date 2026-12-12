#!/usr/bin/env python3
"""Render one deterministic same-source non-illusion decoy locally."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = REPO_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from illusionaudio import render_decoy_file


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render an IllusionAudio decoy WAV locally")
    parser.add_argument("input_wav", help="input WAV file")
    parser.add_argument("output_wav", help="output WAV file")
    parser.add_argument("--seed", type=int, default=20260725, help="global random seed")
    arguments = parser.parse_args(argv)

    try:
        render_decoy_file(arguments.input_wav, arguments.output_wav, arguments.seed)
    except (OSError, TypeError, ValueError, KeyError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
