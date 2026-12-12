"""Sine-wave speech rendering and its command-line interface."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from scipy.signal.windows import hann

from .audio import (
    bandpass_and_decimate,
    load_mono_wav,
    peak_normalize,
    restore_sample_rate,
    write_mono_wav,
)
from .config import SinewaveConfig
from .lpc import (
    IllConditionedFrameError,
    formants_from_lsp,
    lpc_coefficients,
    lpc_to_lsp,
)

MINIMUM_INPUT_SAMPLES = 28


def render_file(
    input_path: str | Path,
    output_path: str | Path,
    config: SinewaveConfig,
) -> Path:
    """Render one local WAV file and return the written output path."""

    samples, sample_rate = load_mono_wav(input_path)
    if samples.size < MINIMUM_INPUT_SAMPLES:
        raise ValueError(
            f"input WAV must contain at least {MINIMUM_INPUT_SAMPLES} samples "
            "for zero-phase filtering"
        )

    filtered = bandpass_and_decimate(
        samples,
        sample_rate,
        config.low_hz,
        config.high_hz,
        config.decimation_factor,
    )
    filtered = peak_normalize(filtered)
    if np.any(filtered):
        synthesized = _synthesize(filtered, sample_rate / config.decimation_factor, config)
        restored = restore_sample_rate(synthesized, config.decimation_factor, len(samples))
        rendered = peak_normalize(restored)
    else:
        rendered = np.zeros(len(samples), dtype=np.float64)
    return write_mono_wav(output_path, rendered, sample_rate)


def _synthesize(samples: np.ndarray, sample_rate: float, config: SinewaveConfig) -> np.ndarray:
    frame_length = config.frame_length
    frame_step = max(1, int(frame_length * config.frame_advance))
    output = np.zeros_like(samples)
    window = hann(frame_length)
    frame_positions = np.arange(frame_length, dtype=np.float64)

    for start in range(0, len(samples), frame_step):
        frame = samples[start : start + frame_length]
        if len(frame) != frame_length:
            continue
        try:
            coefficients = lpc_coefficients(frame, config.lpc_order)
        except IllConditionedFrameError:
            continue
        if coefficients is None:
            continue
        line_spectral_pairs = lpc_to_lsp(coefficients)
        frequencies, bandwidths = formants_from_lsp(line_spectral_pairs, sample_rate)
        rms = np.sqrt(np.mean(frame**2))
        synthesized_frame = np.zeros(frame_length, dtype=np.float64)

        for frequency, bandwidth in zip(frequencies, bandwidths):
            if frequency <= 90.0 or not np.isfinite(frequency + bandwidth):
                continue
            amplitude = np.exp(bandwidth / config.bandwidth_scale)
            phase = frequency * (frame_positions + start) / (sample_rate / (2 * np.pi))
            synthesized_frame += np.sin(phase) * amplitude

        output[start : start + frame_length] += window * synthesized_frame * rms
    return output


def create_argument_parser() -> argparse.ArgumentParser:
    """Create the historical renderer CLI parser."""

    parser = argparse.ArgumentParser(
        description="Convert a WAV file to IllusionAudio sine-wave speech",
    )
    parser.add_argument("input_wav", help="input WAV file")
    parser.add_argument(
        "output_wav",
        nargs="?",
        default=None,
        help="output WAV file; defaults to <input>_sws.wav",
    )
    parser.add_argument("--low", type=float, default=100.0, help="low band-pass cutoff in Hz")
    parser.add_argument("--high", type=float, default=3000.0, help="high band-pass cutoff in Hz")
    parser.add_argument("--order", "-o", type=int, default=6, help="number of sine components")
    parser.add_argument(
        "--bw_amp",
        type=float,
        default=50.0,
        help="bandwidth amplitude scaling",
    )
    parser.add_argument("--decimate", "-d", type=int, default=6, help="analysis decimation factor")
    parser.add_argument("--window", "-w", type=int, default=300, help="LPC frame length")
    parser.add_argument(
        "--overlap",
        "-l",
        dest="frame_advance",
        type=float,
        default=0.30,
        help="legacy name for the frame-advance fraction (default: 0.3)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the renderer CLI while retaining all historical argument names."""

    arguments = create_argument_parser().parse_args(argv)
    input_path = Path(arguments.input_wav)
    output_path = (
        Path(arguments.output_wav)
        if arguments.output_wav is not None
        else input_path.with_name(f"{input_path.stem}_sws{input_path.suffix}")
    )
    try:
        config = SinewaveConfig(
            low_hz=arguments.low,
            high_hz=arguments.high,
            component_order=arguments.order,
            bandwidth_scale=arguments.bw_amp,
            decimation_factor=arguments.decimate,
            frame_length=arguments.window,
            frame_advance=arguments.frame_advance,
        )
        print(f"Reading {input_path}")
        render_file(input_path, output_path, config)
        print(f"Wrote {output_path}")
    except (OSError, TypeError, ValueError, np.linalg.LinAlgError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0
