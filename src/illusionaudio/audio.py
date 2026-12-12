"""WAV I/O and signal processing used by the renderer."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, filtfilt, resample_poly


def load_mono_wav(path: str | Path) -> tuple[np.ndarray, int]:
    """Load PCM or floating-point WAV audio as finite float64 mono samples."""

    sample_rate, raw_samples = wavfile.read(Path(path))
    if sample_rate <= 0:
        raise ValueError("WAV sample rate must be positive")
    if raw_samples.ndim not in (1, 2):
        raise ValueError("WAV data must be mono or channel-last multi-channel audio")
    if raw_samples.ndim == 2 and raw_samples.shape[1] == 0:
        raise ValueError("WAV data must contain at least one channel")

    samples = _pcm_to_float(raw_samples)
    if samples.ndim == 2:
        samples = np.mean(samples, axis=1)
    if not np.all(np.isfinite(samples)):
        raise ValueError("WAV data contains non-finite samples")
    return np.asarray(samples, dtype=np.float64), int(sample_rate)


def write_mono_wav(path: str | Path, samples: np.ndarray, sample_rate: int) -> Path:
    """Write finite mono samples as signed 16-bit PCM WAV audio."""

    output_path = Path(path)
    values = np.asarray(samples, dtype=np.float64)
    if values.ndim != 1:
        raise ValueError("output WAV data must be mono")
    if not np.all(np.isfinite(values)):
        raise ValueError("output WAV data contains non-finite samples")
    if sample_rate <= 0:
        raise ValueError("output sample rate must be positive")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.round(np.clip(values, -1.0, 1.0) * np.iinfo(np.int16).max).astype(np.int16)
    wavfile.write(output_path, sample_rate, pcm)
    return output_path


def peak_normalize(samples: np.ndarray, peak: float = 0.5) -> np.ndarray:
    """Scale finite samples to a target absolute peak, preserving all-zero audio."""

    values = np.asarray(samples, dtype=np.float64)
    if not np.all(np.isfinite(values)):
        raise ValueError("cannot normalize non-finite samples")
    maximum = float(np.max(np.abs(values))) if values.size else 0.0
    if maximum == 0.0:
        return np.zeros_like(values)
    return values * (peak / maximum)


def bandpass_and_decimate(
    samples: np.ndarray,
    sample_rate: int,
    low_hz: float,
    high_hz: float,
    factor: int,
) -> np.ndarray:
    """Apply historical pre-emphasis and a fourth-order zero-phase band-pass."""

    if high_hz >= sample_rate / 2:
        raise ValueError("high_hz must be below the input Nyquist frequency")
    emphasized = filtfilt([1.0], [1.0, 0.75], samples)
    numerator, denominator = butter(
        4,
        Wn=[low_hz, high_hz],
        btype="bandpass",
        fs=sample_rate,
    )
    return filtfilt(numerator, denominator, emphasized)[::factor]


def restore_sample_rate(samples: np.ndarray, factor: int, length: int) -> np.ndarray:
    """Polyphase-upsample and restore the exact original sample count."""

    restored = resample_poly(samples, factor, 1)
    if len(restored) >= length:
        return restored[:length]
    return np.pad(restored, (0, length - len(restored)))


def _pcm_to_float(samples: np.ndarray) -> np.ndarray:
    if np.issubdtype(samples.dtype, np.floating):
        return samples.astype(np.float64)
    if np.issubdtype(samples.dtype, np.signedinteger):
        scale = float(max(abs(np.iinfo(samples.dtype).min), np.iinfo(samples.dtype).max))
        return samples.astype(np.float64) / scale
    if np.issubdtype(samples.dtype, np.unsignedinteger):
        midpoint = float(np.iinfo(samples.dtype).max + 1) / 2.0
        return (samples.astype(np.float64) - midpoint) / midpoint
    raise ValueError(f"unsupported WAV sample type: {samples.dtype}")
