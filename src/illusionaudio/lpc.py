"""Linear prediction helpers for the IllusionAudio renderer."""

from __future__ import annotations

import numpy as np
from scipy.signal import correlate


class IllConditionedFrameError(ValueError):
    """Raised when one frame cannot support stable LPC recursion."""


def lpc_coefficients(frame: np.ndarray, order: int) -> np.ndarray | None:
    """Compute LPC coefficients, returning ``None`` for silent frames."""

    autocorrelation = correlate(frame, frame)[len(frame) - 1 :] / np.sqrt(len(frame))
    if autocorrelation[0] <= np.finfo(np.float64).eps:
        return None
    coefficients, _error = _levinson(autocorrelation, order)
    return coefficients


def lpc_to_lsp(coefficients: np.ndarray) -> np.ndarray:
    """Convert LPC coefficients to line spectral pairs."""

    length = len(coefficients) + 1
    padded = np.zeros(length)
    padded[:-1] = coefficients
    symmetric = np.zeros(length)
    antisymmetric = np.zeros(length)
    for index in range(length):
        reverse_index = length - index - 1
        symmetric[index] = padded[index] + padded[reverse_index]
        antisymmetric[index] = padded[index] - padded[reverse_index]

    symmetric_roots = np.sort(np.angle(np.roots(symmetric)))
    antisymmetric_roots = np.sort(np.angle(np.roots(antisymmetric)))
    half = len(symmetric_roots) // 2
    return np.vstack((symmetric_roots[:half], antisymmetric_roots[:half])).T


def formants_from_lsp(
    line_spectral_pairs: np.ndarray,
    sample_rate: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Convert LSP pair positions to formant frequency and bandwidth."""

    scale = sample_rate / (2 * np.pi)
    cosines = np.cos(line_spectral_pairs)
    sines = np.sin(line_spectral_pairs)
    frequencies = -np.arctan2(np.mean(sines, axis=-1), np.mean(cosines, axis=-1)) * scale
    differences = np.diff(line_spectral_pairs, axis=-1)[..., 0]
    bandwidths = -0.5 * np.minimum((2 * np.pi) - np.abs(differences), np.abs(differences)) * scale
    return frequencies, bandwidths


def _levinson(autocorrelation: np.ndarray, order: int) -> tuple[np.ndarray, float]:
    if order > len(autocorrelation) - 1:
        raise ValueError("LPC order must be smaller than the frame length")

    coefficients = np.empty(order + 1, dtype=np.float64)
    temporary = np.empty(order + 1, dtype=np.float64)
    coefficients[0] = 1.0
    error = float(autocorrelation[0])

    for index in range(1, order + 1):
        accumulator = autocorrelation[index]
        for previous in range(1, index):
            accumulator += coefficients[previous] * autocorrelation[index - previous]
        if abs(error) <= np.finfo(np.float64).eps:
            raise IllConditionedFrameError("LPC analysis encountered a singular frame")
        reflection = -accumulator / error
        coefficients[index] = reflection
        temporary[:index] = coefficients[:index]
        for previous in range(1, index):
            coefficients[previous] += reflection * temporary[index - previous]
        error *= 1 - reflection * reflection

    return coefficients, error
