from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_installed_wheel_default_sampling_and_decoy_rendering(tmp_path):
    wheel_dir = tmp_path / "wheel"
    install_dir = tmp_path / "install"
    wheel_dir.mkdir()
    input_path = tmp_path / "input.wav"
    output_path = tmp_path / "decoy.wav"
    time = np.arange(1_600, dtype=np.float64) / 16_000
    samples = np.round(
        0.3 * np.sin(2 * np.pi * 220 * time) * np.iinfo(np.int16).max
    ).astype(np.int16)
    wavfile.write(input_path, 16_000, samples)

    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "wheel",
            "--no-deps",
            "--no-build-isolation",
            "--wheel-dir",
            str(wheel_dir),
            str(REPO_ROOT),
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    )
    wheel_path = next(wheel_dir.glob("illusionaudio-*.whl"))
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--no-deps",
            "--target",
            str(install_dir),
            str(wheel_path),
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    )

    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(install_dir)
    completed = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "from illusionaudio import render_decoy_file, sample_sinewave_config; "
                "config = sample_sinewave_config(20260725, 'installed', 1); "
                "assert 75.0 <= config.low_hz <= 125.0; "
                f"result = render_decoy_file({str(input_path)!r}, "
                f"{str(output_path)!r}, seed=17); "
                "assert result.exists()"
            ),
        ],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )

    assert completed.returncode == 0, completed.stderr
    assert output_path.exists()
