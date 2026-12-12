from __future__ import annotations

import numpy as np
import pytest
from scipy.io import wavfile


@pytest.fixture
def example_wav(tmp_path):
    sample_rate = 16_000
    time = np.arange(int(sample_rate * 0.6)) / sample_rate
    left = 0.35 * np.sin(2 * np.pi * 220 * time)
    right = 0.25 * np.sin(2 * np.pi * 660 * time)
    stereo = np.column_stack((left, right))
    samples = np.round(stereo * np.iinfo(np.int16).max).astype(np.int16)
    path = tmp_path / "input.wav"
    wavfile.write(path, sample_rate, samples)
    return path
