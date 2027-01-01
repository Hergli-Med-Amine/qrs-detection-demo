"""Match detections to reference beats, then compute detection metrics and heart-rate error."""

from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

TOLERANCE_S = 0.150  # matching window on each side of a reference beat

HEART_RATE_WINDOW_S = 10


@dataclass(frozen=True)
class Matching:
    """Result of comparing detections with reference beats. Positions are sample indices."""

    true_positives: int
    false_positives: NDArray[np.int64]  # detections with no reference beat
    false_negatives: NDArray[np.int64]  # reference beats with no detection


@dataclass(frozen=True)
class Metrics:
    """Beat counts and the scores computed from them. A score is NaN when it is undefined."""

    tp: int
    fp: int
    fn: int

    @property
    def sensitivity(self) -> float:
        return ratio(self.tp, self.tp + self.fn)

    @property
    def ppv(self) -> float:
        return ratio(self.tp, self.tp + self.fp)

    @property
    def f1(self) -> float:
        return ratio(2 * self.tp, 2 * self.tp + self.fp + self.fn)

    @property
    def detection_error_rate(self) -> float:
        return ratio(self.fp + self.fn, self.tp + self.fn)


@dataclass(frozen=True)
class HeartRateError:
    """Mean absolute heart-rate error, and how many windows it is based on."""

    mae_bpm: float
    windows_compared: int
    windows_total: int


def ratio(numerator: int, denominator: int) -> float:
    return numerator / denominator if denominator else float("nan")


def match_beats(reference: NDArray[np.int64], detected: NDArray[np.int64], fs: int) -> Matching:
    """Pair each reference beat with at most one detection within ±150 ms (limit included).

    Both inputs must be sorted. See docs/adr/0004-evaluation-protocol.md.
    """
    tolerance = round(TOLERANCE_S * fs)
    true_positives = 0
    false_positives = []
    false_negatives = []

    r = d = 0
    while r < len(reference) and d < len(detected):
        if abs(detected[d] - reference[r]) <= tolerance:
            true_positives += 1
            r += 1
            d += 1
        elif detected[d] < reference[r]:
            # Too early for this beat, so too early for all later beats as well.
            false_positives.append(detected[d])
            d += 1
        else:
            # Too late for this beat, and all later detections are even later.
            false_negatives.append(reference[r])
            r += 1

    false_positives.extend(detected[d:])
    false_negatives.extend(reference[r:])
    return Matching(
        true_positives=true_positives,
        false_positives=np.array(false_positives, dtype=np.int64),
        false_negatives=np.array(false_negatives, dtype=np.int64),
    )


def compute_metrics(matching: Matching) -> Metrics:
    """Count the outcomes of one record."""
    return Metrics(
        tp=matching.true_positives,
        fp=len(matching.false_positives),
        fn=len(matching.false_negatives),
    )


def combine(metrics: Iterable[Metrics]) -> Metrics:
    """Overall metrics: add the counts of all records, instead of averaging percentages."""
    records = list(metrics)
    return Metrics(
        tp=sum(m.tp for m in records),
        fp=sum(m.fp for m in records),
        fn=sum(m.fn for m in records),
    )


def heart_rate(beats: NDArray[np.int64], fs: int) -> float:
    """Heart rate in beats per minute from the mean time between beats, NaN below two beats."""
    if len(beats) < 2:
        return float("nan")
    return 60 * fs / float(np.mean(np.diff(beats)))


def heart_rate_error(
    reference: NDArray[np.int64], detected: NDArray[np.int64], fs: int, n_samples: int
) -> HeartRateError:
    """Compare heart rates over consecutive 10 s windows. An incomplete last window is dropped."""
    window = HEART_RATE_WINDOW_S * fs
    starts = range(0, n_samples - window + 1, window)

    errors = []
    for start in starts:
        reference_rate, detected_rate = (
            heart_rate(beats[(beats >= start) & (beats < start + window)], fs)
            for beats in (reference, detected)
        )
        error = abs(detected_rate - reference_rate)
        if not np.isnan(error):
            errors.append(error)

    return HeartRateError(
        mae_bpm=float(np.mean(errors)) if errors else float("nan"),
        windows_compared=len(errors),
        windows_total=len(starts),
    )
