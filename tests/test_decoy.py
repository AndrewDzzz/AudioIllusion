from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

from illusionaudio.decoy import DecoyConfig, render_decoy_file

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_same_seed_produces_identical_decoy(tmp_path, example_wav):
    first = render_decoy_file(example_wav, tmp_path / "a.wav", seed=11)
    second = render_decoy_file(example_wav, tmp_path / "b.wav", seed=11)

    assert first.read_bytes() == second.read_bytes()


def test_different_seeds_produce_different_decoys(tmp_path, example_wav):
    first = render_decoy_file(example_wav, tmp_path / "a.wav", seed=11)
    second = render_decoy_file(example_wav, tmp_path / "b.wav", seed=12)

    assert first.read_bytes() != second.read_bytes()


def test_decoy_preserves_wav_shape_and_normalizes_peak(tmp_path, example_wav):
    output_path = render_decoy_file(example_wav, tmp_path / "decoy.wav", seed=7)

    sample_rate, samples = wavfile.read(output_path)

    assert sample_rate == 16_000
    assert samples.dtype == np.int16
    assert samples.ndim == 1
    assert len(samples) == 9_600
    assert np.max(np.abs(samples.astype(np.int32))) <= 16_384
    assert np.max(np.abs(samples.astype(np.int32))) >= 16_383


@pytest.mark.parametrize("sample_rate", [8_000, 16_000, 48_000])
def test_decoy_renders_at_representative_sample_rates(tmp_path, sample_rate):
    length = sample_rate // 10
    time = np.arange(length, dtype=np.float64) / sample_rate
    samples = np.round(
        0.3 * np.sin(2 * np.pi * 220 * time) * np.iinfo(np.int16).max
    ).astype(np.int16)
    input_path = tmp_path / f"input-{sample_rate}.wav"
    output_path = tmp_path / f"output-{sample_rate}.wav"
    wavfile.write(input_path, sample_rate, samples)

    render_decoy_file(input_path, output_path, seed=17)

    actual_rate, rendered = wavfile.read(output_path)
    assert actual_rate == sample_rate
    assert len(rendered) == length
    assert np.any(rendered)


def test_decoy_rejects_unsupported_sample_rate(tmp_path):
    input_path = tmp_path / "unsupported-rate.wav"
    wavfile.write(input_path, 200, np.zeros(16, dtype=np.int16))

    with pytest.raises(ValueError, match="invalid for input sample rate 200 Hz"):
        render_decoy_file(
            input_path,
            tmp_path / "decoy.wav",
            seed=7,
            config=DecoyConfig(),
        )


def test_decoy_rejects_input_below_filter_minimum(tmp_path):
    input_path = tmp_path / "too-short.wav"
    wavfile.write(input_path, 16_000, np.zeros(15, dtype=np.int16))

    with pytest.raises(ValueError, match="at least 16 samples"):
        render_decoy_file(input_path, tmp_path / "decoy.wav", seed=7)


def test_decoy_accepts_filter_minimum_length(tmp_path):
    input_path = tmp_path / "minimum.wav"
    output_path = tmp_path / "decoy.wav"
    wavfile.write(input_path, 16_000, np.zeros(16, dtype=np.int16))

    render_decoy_file(input_path, output_path, seed=7)

    sample_rate, rendered = wavfile.read(output_path)
    assert sample_rate == 16_000
    assert len(rendered) == 16


@pytest.mark.parametrize(
    ("values", "message"),
    [
        ({"low_hz": 0.0}, "low_hz"),
        ({"low_hz": 3_500.0, "high_hz": 3_500.0}, "high_hz"),
        ({"snr_db": float("nan")}, "snr_db"),
    ],
)
def test_decoy_config_rejects_invalid_values(values, message):
    with pytest.raises((TypeError, ValueError), match=message):
        DecoyConfig(**values)


def test_local_decoy_cli_renders_wav(tmp_path, example_wav):
    output_path = tmp_path / "cli-decoy.wav"

    completed = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "render_decoy.py"),
            str(example_wav),
            str(output_path),
            "--seed",
            "17",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    assert output_path.exists()


def test_local_decoy_cli_reports_public_short_input_error(tmp_path):
    input_path = tmp_path / "too-short.wav"
    output_path = tmp_path / "decoy.wav"
    wavfile.write(input_path, 16_000, np.zeros(15, dtype=np.int16))

    completed = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "render_decoy.py"),
            str(input_path),
            str(output_path),
            "--seed",
            "17",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 1
    assert "at least 16 samples" in completed.stderr
    assert "padlen" not in completed.stderr
    assert "Traceback" not in completed.stderr
    assert not output_path.exists()
