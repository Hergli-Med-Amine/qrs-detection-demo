import numpy as np
import pytest
from synthetic import FS, make_ecg

from qrs import neurokit_ref
from qrs.data import load_record
from qrs.evaluate import compute_metrics, match_beats


def test_finds_the_peaks_of_a_synthetic_ecg() -> None:
    peaks = [FS * second for second in range(1, 30)]
    signal = make_ecg(peaks, [1.0] * len(peaks), 30 * FS)

    metrics = compute_metrics(match_beats(np.array(peaks), neurokit_ref.detect(signal, FS), FS))

    assert (metrics.tp, metrics.fp, metrics.fn) == (len(peaks), 0, 0)


@pytest.mark.integration
def test_record_100_is_detected_well() -> None:
    record = load_record("100")

    detected = neurokit_ref.detect(record.signal, record.fs)
    metrics = compute_metrics(match_beats(record.beat_samples, detected, record.fs))

    assert metrics.sensitivity > 0.99
    assert metrics.ppv > 0.99
