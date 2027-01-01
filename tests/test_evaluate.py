import math

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st
from numpy.typing import NDArray

from qrs.data import load_record
from qrs.evaluate import Metrics, combine, compute_metrics, heart_rate_error, match_beats

FS = 360  # so 150 ms is 54 samples

# Close together on purpose, so that matching windows often overlap.
beat_lists = st.lists(st.integers(0, 600), max_size=8, unique=True).map(sorted)


def beats(samples: list[int]) -> NDArray[np.int64]:
    return np.array(samples, dtype=np.int64)


@pytest.mark.parametrize(
    ("reference", "detected", "expected"),
    [
        pytest.param([1000], [1000], (1, 0, 0), id="exact match"),
        pytest.param([1000], [1054], (1, 0, 0), id="150 ms late"),
        pytest.param([1000], [946], (1, 0, 0), id="150 ms early"),
        pytest.param([1000], [1055], (0, 1, 1), id="just over 150 ms late"),
        pytest.param([1000], [945], (0, 1, 1), id="just over 150 ms early"),
        pytest.param([1000], [990, 1010], (1, 1, 0), id="two detections for one beat"),
        pytest.param([1000, 1050], [1025], (1, 0, 1), id="one detection for two beats"),
        pytest.param([100, 150], [130, 200], (2, 0, 0), id="overlapping windows"),
        pytest.param([], [], (0, 0, 0), id="both empty"),
        pytest.param([1000], [], (0, 0, 1), id="no detection"),
        pytest.param([], [1000], (0, 1, 0), id="no reference beat"),
    ],
)
def test_match_beats(
    reference: list[int], detected: list[int], expected: tuple[int, int, int]
) -> None:
    metrics = compute_metrics(match_beats(beats(reference), beats(detected), FS))

    assert (metrics.tp, metrics.fp, metrics.fn) == expected


def test_match_beats_reports_where_the_errors_are() -> None:
    matching = match_beats(beats([1000, 2000, 3000]), beats([1000, 2500, 3000]), FS)

    assert matching.false_positives.tolist() == [2500]
    assert matching.false_negatives.tolist() == [2000]


@given(beat_lists, beat_lists)
def test_every_beat_and_detection_is_counted_once(
    reference: list[int], detected: list[int]
) -> None:
    metrics = compute_metrics(match_beats(beats(reference), beats(detected), FS))

    assert metrics.tp + metrics.fn == len(reference)
    assert metrics.tp + metrics.fp == len(detected)


def most_pairs(reference: list[int], detected: list[int]) -> int:
    """Largest possible number of pairs, found by trying every choice."""
    if not reference:
        return 0
    first, rest = reference[0], reference[1:]
    best = most_pairs(rest, detected)
    for i, sample in enumerate(detected):
        if abs(sample - first) <= 54:
            best = max(best, 1 + most_pairs(rest, detected[:i] + detected[i + 1 :]))
    return best


@given(beat_lists, beat_lists)
def test_match_beats_finds_as_many_pairs_as_possible(
    reference: list[int], detected: list[int]
) -> None:
    matching = match_beats(beats(reference), beats(detected), FS)

    assert matching.true_positives == most_pairs(reference, detected)


def test_metrics_formulas() -> None:
    metrics = Metrics(tp=90, fp=30, fn=10)

    assert metrics.sensitivity == pytest.approx(90 / 100)
    assert metrics.ppv == pytest.approx(90 / 120)
    assert metrics.f1 == pytest.approx(2 * 0.9 * 0.75 / (0.9 + 0.75))
    assert metrics.detection_error_rate == pytest.approx(40 / 100)


def test_metrics_are_nan_when_undefined() -> None:
    metrics = Metrics(tp=0, fp=0, fn=0)

    assert math.isnan(metrics.sensitivity)
    assert math.isnan(metrics.ppv)


def test_combine_adds_counts_instead_of_averaging() -> None:
    overall = combine([Metrics(tp=1, fp=0, fn=1), Metrics(tp=98, fp=0, fn=0)])

    assert overall == Metrics(tp=99, fp=0, fn=1)
    assert overall.sensitivity == pytest.approx(0.99)  # the average would be 0.75


def test_heart_rate_error() -> None:
    # Two 10 s windows. Reference: one beat per second, 60 bpm.
    reference = beats([FS * second for second in range(20)])
    # Same in the first window; only every second beat in the next one, 30 bpm.
    detected = beats([FS * second for second in [*range(10), 10, 12, 14, 16, 18]])

    error = heart_rate_error(reference, detected, FS, n_samples=20 * FS)

    assert error.mae_bpm == pytest.approx((0 + 30) / 2)
    assert error.windows_compared == error.windows_total == 2


def test_heart_rate_error_reports_windows_it_cannot_compare() -> None:
    reference = beats([FS * second for second in range(20)])
    detected = reference[:10]  # nothing detected in the second window

    error = heart_rate_error(reference, detected, FS, n_samples=25 * FS)

    assert error.mae_bpm == 0
    assert error.windows_compared == 1
    assert error.windows_total == 2  # the incomplete 5 s window is dropped


@pytest.mark.integration
def test_reference_against_itself_is_perfect() -> None:
    record = load_record("100")

    metrics = compute_metrics(match_beats(record.beat_samples, record.beat_samples, record.fs))
    error = heart_rate_error(
        record.beat_samples, record.beat_samples, record.fs, len(record.signal)
    )

    assert metrics.sensitivity == metrics.ppv == metrics.f1 == 1
    assert metrics.detection_error_rate == 0
    assert error.mae_bpm == 0
    assert error.windows_compared == error.windows_total == 180
