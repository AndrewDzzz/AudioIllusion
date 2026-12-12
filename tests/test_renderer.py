from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

from illusionaudio import SinewaveConfig, render_file
from illusionaudio.audio import load_mono_wav

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_load_mono_wav_averages_integer_channels(tmp_path):
    path = tmp_path / "stereo.wav"
    stereo = np.array([[1000, 3000], [-2000, 2000]], dtype=np.int16)
    wavfile.write(path, 8000, stereo)

    samples, sample_rate = load_mono_wav(path)

    assert sample_rate == 8000
    np.testing.assert_allclose(samples, np.array([2000.0, 0.0]) / 32768.0)


def test_render_file_writes_mono_wav_at_input_rate(example_wav, tmp_path):
    output_path = tmp_path / "rendered.wav"

    result = render_file(example_wav, output_path, SinewaveConfig())

    sample_rate, rendered = wavfile.read(result)
    assert result == output_path
    assert sample_rate == 16_000
    assert rendered.ndim == 1
    assert len(rendered) == 9_600
    assert np.any(rendered)
    assert np.max(np.abs(rendered.astype(np.int32))) <= 16_384


def test_render_file_normalizes_silence_without_nan(tmp_path):
    input_path = tmp_path / "silence.wav"
    output_path = tmp_path / "rendered.wav"
    wavfile.write(input_path, 16_000, np.zeros(4_800, dtype=np.int16))

    render_file(input_path, output_path, SinewaveConfig())

    sample_rate, rendered = wavfile.read(output_path)
    assert sample_rate == 16_000
    assert len(rendered) == 4_800
    assert np.array_equal(rendered, np.zeros(4_800, dtype=np.int16))


def test_render_file_skips_one_ill_conditioned_lpc_frame(tmp_path):
    input_path = tmp_path / "sparse.wav"
    output_path = tmp_path / "rendered.wav"
    samples = np.zeros(9_600, dtype=np.float32)
    samples[:800] = np.random.default_rng(7).normal(0.0, 0.2, 800)
    wavfile.write(input_path, 16_000, samples)

    render_file(input_path, output_path, SinewaveConfig())

    sample_rate, rendered = wavfile.read(output_path)
    assert sample_rate == 16_000
    assert len(rendered) == len(samples)
    assert np.any(rendered)


def test_render_file_rejects_input_below_filter_minimum(tmp_path):
    input_path = tmp_path / "too-short.wav"
    wavfile.write(input_path, 16_000, np.zeros(27, dtype=np.int16))

    with pytest.raises(ValueError, match="at least 28 samples"):
        render_file(input_path, tmp_path / "rendered.wav", SinewaveConfig())


def test_render_file_accepts_filter_minimum_length(tmp_path):
    input_path = tmp_path / "minimum.wav"
    output_path = tmp_path / "rendered.wav"
    wavfile.write(input_path, 16_000, np.zeros(28, dtype=np.int16))

    render_file(input_path, output_path, SinewaveConfig())

    sample_rate, rendered = wavfile.read(output_path)
    assert sample_rate == 16_000
    assert len(rendered) == 28


def test_historical_cli_flags_render_audio(example_wav, tmp_path):
    output_path = tmp_path / "legacy.wav"

    completed = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "main.py"),
            str(example_wav),
            str(output_path),
            "--low",
            "120",
            "--high",
            "2800",
            "--order",
            "5",
            "--bw_amp",
            "45",
            "--decimate",
            "4",
            "--window",
            "240",
            "--overlap",
            "0.25",
        ],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    assert output_path.exists()
