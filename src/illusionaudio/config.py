"""Configuration and deterministic seed helpers for illusion rendering."""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True, slots=True)
class SinewaveConfig:
    """Validated parameters for the sine-wave speech renderer."""

    low_hz: float = 100.0
    high_hz: float = 3000.0
    component_order: int = 6
    bandwidth_scale: float = 50.0
    decimation_factor: int = 6
    frame_length: int = 300
    frame_advance: float = 0.30

    def __post_init__(self) -> None:
        _require_finite_number("low_hz", self.low_hz)
        _require_finite_number("high_hz", self.high_hz)
        _require_finite_number("bandwidth_scale", self.bandwidth_scale)
        _require_finite_number("frame_advance", self.frame_advance)
        _require_positive_integer("component_order", self.component_order)
        _require_positive_integer("decimation_factor", self.decimation_factor)
        _require_positive_integer("frame_length", self.frame_length)

        if self.low_hz <= 0:
            raise ValueError("low_hz must be positive")
        if self.high_hz <= self.low_hz:
            raise ValueError("high_hz must be greater than low_hz")
        if self.bandwidth_scale <= 0:
            raise ValueError("bandwidth_scale must be positive")
        if not 0 < self.frame_advance < 1:
            raise ValueError("frame_advance must be between 0 and 1")
        if self.frame_length <= self.lpc_order:
            raise ValueError("frame_length must be greater than lpc_order")

    @property
    def lpc_order(self) -> int:
        """Return the historical LPC order derived from component count."""

        return 2 * self.component_order + 2


def load_config(path: str | Path) -> SinewaveConfig:
    """Load and validate a renderer configuration from a JSON object."""

    config_path = Path(path)
    with config_path.open(encoding="utf-8") as config_file:
        values = json.load(config_file)
    if not isinstance(values, dict):
        raise TypeError("renderer configuration must be a JSON object")
    try:
        return SinewaveConfig(**values)
    except TypeError as error:
        raise ValueError(f"invalid renderer configuration: {error}") from error


def stable_seed(seed: int, *parts: Any) -> int:
    """Derive a reproducible unsigned 64-bit child seed with SHA-256."""

    if not isinstance(seed, int) or isinstance(seed, bool):
        raise TypeError("seed must be an integer")

    digest = hashlib.sha256()
    for value in (seed, *parts):
        encoded = json.dumps(
            value,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
        digest.update(len(encoded).to_bytes(8, "big"))
        digest.update(encoded)
    return int.from_bytes(digest.digest()[:8], "big", signed=False)


def _require_finite_number(name: str, value: object) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} must be a number")
    if not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")


def _require_positive_integer(name: str, value: object) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an integer")
    if value < 1:
        raise ValueError(f"{name} must be a positive integer")
