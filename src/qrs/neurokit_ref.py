"""Reference detector: NeuroKit2 with its default method."""

import neurokit2 as nk
import numpy as np
from numpy.typing import NDArray


def detect(signal: NDArray[np.float64], fs: int) -> NDArray[np.int64]:
    """Return the sample index of each R-peak found by NeuroKit2."""
    cleaned = nk.ecg_clean(signal, sampling_rate=fs)
    _, info = nk.ecg_peaks(cleaned, sampling_rate=fs)
    return np.asarray(info["ECG_R_Peaks"], dtype=np.int64)
