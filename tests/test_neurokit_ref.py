import numpy as np
import pytest

from qrs import neurokit_ref
from qrs.data import load_record
from qrs.evaluate import compute_metrics, match_beats

FS = 360


def test_finds_the_peaks_of_a_synthetic_ecg() -> None:
    # One narrow spike per second (20 ms wide, like a QRS) plus a little noise.
    peaks = np.arange(1, 30) * FS
    samples = np.arange(30 * FS)
    signal = np.random.default_rng(seed=0).normal(scale=0.01, size=len(samples))
    for peak in peaks:
        signal += np.exp(-0.5 * ((samples - peak) / (0.010 * FS)) ** 2)

    metrics = compute_metrics(match_beats(peaks, neurokit_ref.detect(signal, FS), FS))

    assert (metrics.tp, metrics.fp, metrics.fn) == (len(peaks), 0, 0)


@pytest.mark.integration
def test_record_100_is_detected_well() -> None:
    record = load_record("100")

    detected = neurokit_ref.detect(record.signal, record.fs)
    metrics = compute_metrics(match_beats(record.beat_samples, detected, record.fs))

    assert metrics.sensitivity > 0.99
    assert metrics.ppv > 0.99
