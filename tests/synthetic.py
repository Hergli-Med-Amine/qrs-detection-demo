"""Synthetic ECG with known R-peaks."""

from collections.abc import Sequence

import numpy as np
from numpy.typing import NDArray

FS = 360


def make_ecg(
    peaks: Sequence[int], heights: Sequence[float], n_samples: int, noise: float = 0.01
) -> NDArray[np.float64]:
    """Draw one narrow QRS-like spike (10 ms standard deviation) per peak, plus noise."""
    samples = np.arange(n_samples)
    ecg = np.random.default_rng(seed=0).normal(scale=noise, size=n_samples)
    for peak, height in zip(peaks, heights, strict=True):
        ecg += height * np.exp(-0.5 * ((samples - peak) / (0.010 * FS)) ** 2)
    return ecg
