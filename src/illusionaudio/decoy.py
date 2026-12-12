"""Deterministic same-source non-illusion decoy rendering."""

from __future__ import annotations

import argparse
import math
import random
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfiltfilt

from .audio import load_mono_wav, peak_normalize, write_mono_wav
from .config import stable_seed
from .sampling import _sample_uniform, load_parameter_distributions

MINIMUM_INPUT_SAMPLES = 16


@dataclass(frozen=True, slots=True)
class DecoyConfig:
    """Concrete band-pass and RMS-relative noise parameters for one decoy."""

    low_hz: float = 105.0
    high_hz: float = 3700.0
    snr_db: float = 37.0

    def __post_init__(self) -> None:
        for name in ("low_hz", "high_hz", "snr_db"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError(f"{name} must be a number")
            if not math.isfinite(value):
                raise ValueError(f"{name} must be a finite number")
        if self.low_hz <= 0:
            raise ValueError("low_hz must be positive")
        if self.high_hz <= self.low_hz:
            raise ValueError("high_hz must be greater than low_hz")


def render_decoy_file(
    input_path: str | Path,
    output_path: str | Path,
    seed: int,
    config: DecoyConfig | None = None,
) -> Path:
    """Render one deterministic band-passed, noise-augmented decoy WAV."""

    concrete_config = config if config is not None else _sample_decoy_config(seed)
    samples, sample_rate = load_mono_wav(input_path)
    if samples.size < MINIMUM_INPUT_SAMPLES:
        raise ValueError(
            f"input WAV must contain at least {MINIMUM_INPUT_SAMPLES} samples "
            "for zero-phase decoy filtering"
        )
    nyquist = sample_rate / 2.0
    high_hz = min(concrete_config.high_hz, nyquist * 0.95)
    if concrete_config.low_hz >= high_hz:
        raise ValueError(
            "decoy band-pass cutoffs "
            f"({concrete_config.low_hz:g}-{concrete_config.high_hz:g} Hz) "
            f"are invalid for input sample rate {sample_rate} Hz"
        )

    sections = butter(
        2,
        [concrete_config.low_hz, high_hz],
        btype="bandpass",
        fs=sample_rate,
        output="sos",
    )
    filtered = sosfiltfilt(sections, samples)
    signal_rms = float(np.sqrt(np.mean(np.square(filtered)))) if filtered.size else 0.0
    noise_rms = signal_rms / (10.0 ** (concrete_config.snr_db / 20.0))
    rng = np.random.default_rng(stable_seed(seed, "decoy-noise"))
    noisy = filtered + rng.normal(0.0, noise_rms, size=filtered.shape)
    return write_mono_wav(output_path, peak_normalize(noisy), sample_rate)


def _sample_decoy_config(seed: int) -> DecoyConfig:
    distributions = load_parameter_distributions()["decoy"]
    rng = random.Random(stable_seed(seed, "decoy-parameters"))
    return DecoyConfig(
        low_hz=round(_sample_uniform(rng, distributions["low_hz"]), 4),
        high_hz=round(_sample_uniform(rng, distributions["high_hz"]), 4),
        snr_db=round(_sample_uniform(rng, distributions["snr_db"]), 4),
    )


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point for deterministic same-source decoy rendering."""

    parser = argparse.ArgumentParser(
        description="Render a deterministic IllusionAudio same-source decoy WAV"
    )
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
