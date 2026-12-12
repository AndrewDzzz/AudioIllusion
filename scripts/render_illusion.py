#!/usr/bin/env python3
"""Render one local WAV with canonical or randomized illusion parameters."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = REPO_ROOT / "src"
if str(SOURCE_ROOT) not in sys.path:
    sys.path.insert(0, str(SOURCE_ROOT))

from illusionaudio import load_config, render_file, sample_sinewave_config


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render an IllusionAudio WAV locally")
    parser.add_argument("input_wav", help="input WAV file")
    parser.add_argument("output_wav", help="output WAV file")
    parser.add_argument("--config", type=Path, help="canonical or randomized JSON config")
    parser.add_argument("--randomized", action="store_true", help="sample renderer parameters")
    parser.add_argument("--seed", type=int, default=20260725, help="global random seed")
    parser.add_argument("--item-id", help="stable item identifier; defaults to input stem")
    parser.add_argument("--variant-index", type=int, default=1, help="randomized variant index")
    arguments = parser.parse_args(argv)

    input_path = Path(arguments.input_wav)
    try:
        if arguments.randomized:
            config = sample_sinewave_config(
                arguments.seed,
                arguments.item_id or input_path.stem,
                arguments.variant_index,
                arguments.config,
            )
        else:
            config = load_config(
                arguments.config or REPO_ROOT / "configs" / "default.json"
            )
        render_file(input_path, arguments.output_wav, config)
    except (OSError, TypeError, ValueError, KeyError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
