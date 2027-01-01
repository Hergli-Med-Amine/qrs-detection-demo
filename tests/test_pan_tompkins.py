import numpy as np
import pytest
from numpy.typing import NDArray
from synthetic import FS, make_ecg

from qrs import pan_tompkins as pt
from qrs.data import load_record
from qrs.evaluate import compute_metrics, match_beats


def sine(frequency: float) -> NDArray[np.float64]:
    return np.sin(2 * np.pi * frequency * np.arange(10 * FS) / FS)


def gain(frequency: float) -> float:
    """Output amplitude of the band-pass for a sine of amplitude 1, away from the edges."""
    return float(np.max(np.abs(pt.bandpass(sine(frequency), FS)[2 * FS : -2 * FS])))


@pytest.mark.parametrize("frequency", [0.3, 50, 60])  # baseline wander, mains noise
def test_bandpass_removes_noise_frequencies(frequency: float) -> None:
    assert gain(frequency) < 0.01


def test_bandpass_keeps_qrs_frequencies() -> None:
    assert gain(10) > 0.95


def test_every_stage_keeps_the_length() -> None:
    ecg = sine(10)
    filtered = pt.bandpass(ecg, FS)
    slope = pt.derivative(filtered, FS)
    squared = pt.square(slope)

    assert len(ecg) == len(filtered) == len(slope) == len(squared)
    assert len(pt.integrate(squared, FS)) == len(ecg)


def test_derivative_of_a_ramp_is_its_slope() -> None:
    ramp = 3.0 * np.arange(100) / FS  # 3 mV per second

    # The paper's formula has a gain of 1/8 * (2*2 + 2*2*1) = 1 for a straight line.
    assert pt.derivative(ramp, FS)[2:-2] == pytest.approx(3.0)


def test_square_makes_values_positive() -> None:
    assert pt.square(np.array([-2.0, 0.0, 3.0])).tolist() == [4, 0, 9]


def test_integrate_spreads_a_spike_over_150_ms() -> None:
    spike = np.zeros(FS)
    spike[180] = 54

    integrated = pt.integrate(spike, FS)

    assert np.count_nonzero(integrated > 1e-9) == 54
    assert integrated.max() == pytest.approx(1)


@pytest.mark.parametrize("sign", [1, -1])  # QRS pointing up or down
def test_detects_regular_beats(sign: int) -> None:
    peaks = [FS * second for second in range(1, 30)]
    ecg = make_ecg(peaks, [sign] * len(peaks), 30 * FS, noise=0.03)

    detected = pt.detect(ecg, FS)

    assert len(detected) == len(peaks)
    assert np.max(np.abs(detected - peaks)) <= 5  # 14 ms


def test_search_back_finds_a_low_beat() -> None:
    peaks = [FS * second for second in range(1, 30)]
    heights = [1.0] * len(peaks)
    heights[15] = 0.4  # its integrated peak is 0.4^2 = 16 %: between the two thresholds
    ecg = make_ecg(peaks, heights, 30 * FS)
    without_search_back = pt.Params(rr_missed=float("inf"))

    assert len(pt.detect(ecg, FS)) == len(peaks)
    assert len(pt.detect(ecg, FS, without_search_back)) == len(peaks) - 1


def test_analyse_gives_one_threshold_per_candidate() -> None:
    peaks = [FS * second for second in range(1, 30)]

    analysis = pt.analyse(make_ecg(peaks, [1.0] * len(peaks), 30 * FS), FS)

    assert len(analysis.thresholds) == len(analysis.candidates)


def candidate(seconds: float, slope: float) -> pt.Candidate:
    return pt.Candidate(round(seconds * FS), integrated_peak=1, filtered_peak=1, slope=slope)


@pytest.mark.parametrize(
    ("seconds", "slope", "expected_beats"),
    [
        pytest.param(1.3, 0.4, 1, id="soon and flat: T-wave"),
        pytest.param(1.3, 0.6, 2, id="soon but steep: QRS"),
        pytest.param(1.4, 0.4, 2, id="flat but later than 360 ms: QRS"),
    ],
)
def test_t_wave_rule(seconds: float, slope: float, expected_beats: int) -> None:
    beats, _ = pt.select_beats(
        [candidate(1, slope=1), candidate(seconds, slope)],
        integrated_levels=pt.Levels(signal=1, noise=0),
        filtered_levels=pt.Levels(signal=1, noise=0),
        fs=FS,
    )

    assert len(beats) == expected_beats


def test_rhythm_becomes_irregular_and_then_follows_a_new_rate() -> None:
    rhythm = pt.Rhythm(pt.DEFAULT_PARAMS)
    for _ in range(8):
        rhythm.add(360)
    assert rhythm.is_regular

    rhythm.add(200)
    assert not rhythm.is_regular
    assert rhythm.average() == 360  # the unusual interval is not in the average

    for _ in range(7):
        rhythm.add(200)
    assert rhythm.average() == 200

    rhythm.add(200)
    assert rhythm.is_regular


@pytest.mark.integration
def test_record_100_is_detected_well() -> None:
    record = load_record("100")

    detected = pt.detect(record.signal, record.fs)
    metrics = compute_metrics(match_beats(record.beat_samples, detected, record.fs))

    assert metrics.sensitivity > 0.99
    assert metrics.ppv > 0.99
