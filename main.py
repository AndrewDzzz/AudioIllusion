"""Compatibility wrapper for the historical ``python main.py`` command.

The legacy ``--overlap`` option represented the fraction between successive
frame starts. It maps directly to ``SinewaveConfig.frame_advance``.
"""

from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

SOURCE_ROOT = Path(__file__).resolve().parent / "src"


def _add_source_root() -> None:
    if str(SOURCE_ROOT) not in sys.path:
        sys.path.insert(0, str(SOURCE_ROOT))


def main(argv: Sequence[str] | None = None) -> int:
    """Run the package renderer with the historical command-line interface."""

    _add_source_root()
    from illusionaudio.renderer import main as renderer_main

    return renderer_main(argv)


def process_file(
    input_path: str | Path,
    output_path: str | Path | None = None,
    **kwargs: Any,
) -> Path:
    """Retain the historical programmatic wrapper and keyword names."""

    _add_source_root()
    from illusionaudio import SinewaveConfig, render_file

    aliases = {
        "low": "low_hz",
        "high": "high_hz",
        "order": "component_order",
        "bw_amp": "bandwidth_scale",
        "decimate": "decimation_factor",
        "window": "frame_length",
        "overlap": "frame_advance",
    }
    config_values = {aliases.get(name, name): value for name, value in kwargs.items()}
    config = SinewaveConfig(**config_values)
    input_path = Path(input_path)
    if output_path is None:
        output_path = input_path.with_name(f"{input_path.stem}_sws{input_path.suffix}")
    return render_file(input_path, output_path, config)


if __name__ == "__main__":
    raise SystemExit(main())
