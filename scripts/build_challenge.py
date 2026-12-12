#!/usr/bin/env python3
"""Build one deterministic local IllusionAudio exact-subset challenge manifest."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = REPO_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from illusionaudio.challenges import _add_build_arguments, _run_build


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build a local IllusionAudio exact-subset challenge manifest"
    )
    _add_build_arguments(parser)
    arguments = parser.parse_args(argv)
    return _run_build(arguments)


if __name__ == "__main__":
    raise SystemExit(main())
