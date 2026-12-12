"""Deterministic sampling from the documented renderer distributions."""

from __future__ import annotations

import json
import math
import random
from importlib.resources import files
from pathlib import Path
from typing import Any

from .config import SinewaveConfig, stable_seed

_REQUIRED_DISTRIBUTIONS: dict[str, dict[str, str]] = {
    "sinewave": {
        "low_hz": "uniform",
        "high_hz": "uniform",
        "component_order": "choice",
        "bandwidth_scale": "uniform",
        "decimation_factor": "choice",
        "frame_length": "integer_uniform",
        "frame_advance": "uniform",
    },
    "decoy": {
        "low_hz": "uniform",
        "high_hz": "uniform",
        "snr_db": "uniform",
    },
}


def sample_sinewave_config(
    seed: int,
    item_id: str,
    variant_index: int,
    config_path: str | Path | None = None,
) -> SinewaveConfig:
    """Sample one reproducible sine-wave renderer configuration."""

    if not isinstance(item_id, str) or not item_id:
        raise ValueError("item_id must be a non-empty string")
    if isinstance(variant_index, bool) or not isinstance(variant_index, int):
        raise TypeError("variant_index must be an integer")
    if variant_index < 0:
        raise ValueError("variant_index must be non-negative")

    distributions = load_parameter_distributions(config_path)["sinewave"]
    rng = random.Random(stable_seed(seed, item_id, variant_index))
    return SinewaveConfig(
        low_hz=round(_sample_uniform(rng, distributions["low_hz"], "sinewave.low_hz"), 4),
        high_hz=round(_sample_uniform(rng, distributions["high_hz"], "sinewave.high_hz"), 4),
        component_order=_sample_choice(
            rng,
            distributions["component_order"],
            "sinewave.component_order",
        ),
        bandwidth_scale=round(
            _sample_uniform(
                rng,
                distributions["bandwidth_scale"],
                "sinewave.bandwidth_scale",
            ),
            4,
        ),
        decimation_factor=_sample_choice(
            rng,
            distributions["decimation_factor"],
            "sinewave.decimation_factor",
        ),
        frame_length=_sample_integer_uniform(
            rng,
            distributions["frame_length"],
            "sinewave.frame_length",
        ),
        frame_advance=round(
            _sample_uniform(
                rng,
                distributions["frame_advance"],
                "sinewave.frame_advance",
            ),
            4,
        ),
    )


def load_parameter_distributions(
    path: str | Path | None = None,
) -> dict[str, dict[str, dict[str, Any]]]:
    """Load and validate the machine-readable sine-wave and decoy distributions."""

    if path is None:
        raw_text = (
            files("illusionaudio.configs")
            .joinpath("randomized.json")
            .read_text(encoding="utf-8")
        )
        values = json.loads(raw_text)
    else:
        with Path(path).open(encoding="utf-8") as config_file:
            values = json.load(config_file)
    return _validate_distributions(values)


def _validate_distributions(
    values: object,
) -> dict[str, dict[str, dict[str, Any]]]:
    if not isinstance(values, dict):
        raise TypeError("randomized config must be a JSON object")
    missing_groups = [name for name in _REQUIRED_DISTRIBUTIONS if name not in values]
    if missing_groups:
        raise ValueError(
            "randomized config is missing required keys: "
            f"{', '.join(missing_groups)}"
        )

    for group_name, expected_specs in _REQUIRED_DISTRIBUTIONS.items():
        group = values[group_name]
        if not isinstance(group, dict):
            raise TypeError(f"{group_name} parameter group must be a JSON object")
        missing_params = [param for param in expected_specs if param not in group]
        if missing_params:
            raise ValueError(
                f"{group_name} group is missing required keys: "
                f"{', '.join(missing_params)}"
            )
        for param_name, expected_kind in expected_specs.items():
            _validate_parameter_distribution(
                f"{group_name}.{param_name}",
                group[param_name],
                expected_kind,
            )
    return values


def _validate_parameter_distribution(
    name: str,
    specification: object,
    expected: str,
) -> None:
    if not isinstance(specification, dict):
        raise TypeError(f"{name} distribution must be a JSON object")

    required_keys = (
        ("distribution", "values")
        if expected == "choice"
        else ("distribution", "minimum", "maximum")
    )
    missing = [key for key in required_keys if key not in specification]
    if missing:
        raise ValueError(
            f"{name} distribution is missing required keys: {', '.join(missing)}"
        )

    if specification["distribution"] != expected:
        raise ValueError(f"{name} distribution must be {expected}")

    if expected == "uniform":
        minimum = _require_finite_real(f"{name} minimum", specification["minimum"])
        maximum = _require_finite_real(f"{name} maximum", specification["maximum"])
        if minimum > maximum:
            raise ValueError(f"{name} bounds must be ordered with minimum <= maximum")
        return

    if expected == "integer_uniform":
        minimum = _require_integer(f"{name} minimum", specification["minimum"])
        maximum = _require_integer(f"{name} maximum", specification["maximum"])
        if minimum > maximum:
            raise ValueError(f"{name} bounds must be ordered with minimum <= maximum")
        return

    if expected == "choice":
        values = specification["values"]
        if not isinstance(values, list) or not values:
            raise ValueError(f"{name} values must be a non-empty list")
        if any(isinstance(item, bool) or not isinstance(item, int) for item in values):
            raise TypeError(f"{name} values must contain only integers")
        return

    raise ValueError(f"unsupported distribution kind for {name}: {expected}")


def _require_finite_real(label: str, value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{label} must be a real number")
    if not math.isfinite(value):
        raise ValueError(f"{label} must be a finite real number")
    return float(value)


def _require_integer(label: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{label} must be an integer")
    return value


def _sample_uniform(
    rng: random.Random,
    specification: dict[str, Any],
    name: str = "parameter",
) -> float:
    _validate_parameter_distribution(name, specification, "uniform")
    return rng.uniform(float(specification["minimum"]), float(specification["maximum"]))


def _sample_choice(
    rng: random.Random,
    specification: dict[str, Any],
    name: str = "parameter",
) -> int:
    _validate_parameter_distribution(name, specification, "choice")
    return int(rng.choice(specification["values"]))


def _sample_integer_uniform(
    rng: random.Random,
    specification: dict[str, Any],
    name: str = "parameter",
) -> int:
    _validate_parameter_distribution(name, specification, "integer_uniform")
    return rng.randint(int(specification["minimum"]), int(specification["maximum"]))
