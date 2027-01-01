"""My implementation of the Pan-Tompkins QRS detector.

Pan J., Tompkins W. J., "A real-time QRS detection algorithm", IEEE Trans. Biomed. Eng.,
BME-32(3), 230-236, 1985. Section names and equation numbers below refer to this paper.
Differences from the paper are listed in docs/adr/0006-pan-tompkins-adaptation.md.
"""

from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray
from scipy import signal as sp

type Signal = NDArray[np.float64]


@dataclass(frozen=True)
class Params:
    """Parameters of the detector. The defaults are the paper's values, except where noted."""

    band_hz: tuple[float, float] = (5.0, 15.0)  # "Bandpass Filter": desirable passband
    filter_order: int = 2  # mine: the paper's integer filters only exist for 200 Hz
    integration_s: float = 0.150  # "Moving-Window Integration": 30 samples at 200 Hz
    learning_s: float = 2.0  # learning phase 1
    refractory_s: float = 0.200
    t_wave_s: float = 0.360  # "T-Wave Identification"
    t_wave_slope_ratio: float = 0.5  # "T-Wave Identification"
    threshold_fraction: float = 0.25  # eq. 14 and 19
    second_threshold_ratio: float = 0.5  # eq. 15 and 20
    peak_weight: float = 0.125  # eq. 12, 13, 17 and 18
    search_back_peak_weight: float = 0.25  # eq. 16 and 21
    irregular_threshold_ratio: float = 0.5  # eq. 22 and 23
    rr_count: int = 8  # eq. 24 and 25
    rr_low: float = 0.92  # eq. 26
    rr_high: float = 1.16  # eq. 27
    rr_missed: float = 1.66  # eq. 28


DEFAULT_PARAMS = Params()


def bandpass(ecg: Signal, fs: int, params: Params = DEFAULT_PARAMS) -> Signal:
    """Keep the QRS frequencies; reduce baseline wander, T-waves, muscle and mains noise.

    Section "Bandpass Filter".
    """
    sos = sp.butter(params.filter_order, params.band_hz, btype="bandpass", fs=fs, output="sos")
    # Forward and backward, so the filter does not delay the signal.
    return np.asarray(sp.sosfiltfilt(sos, ecg), dtype=np.float64)


def derivative(filtered: Signal, fs: int) -> Signal:
    """Slope of the signal, with the paper's five-point formula. Section "Derivative", eq. 9."""
    # y[n] = fs/8 * (-x[n-2] - 2x[n-1] + 2x[n+1] + x[n+2]). np.convolve reverses the kernel.
    return np.convolve(filtered, np.array([1, 2, 0, -2, -1]) * fs / 8, mode="same")


def square(slope: Signal) -> Signal:
    """Make every value positive and emphasise steep slopes. Section "Squaring Function"."""
    return slope**2


def integrate(squared: Signal, fs: int, params: Params = DEFAULT_PARAMS) -> Signal:
    """Moving average over 150 ms: one bump per QRS. Section "Moving-Window Integration"."""
    width = round(params.integration_s * fs)
    return np.convolve(squared, np.full(width, 1 / width), mode="same")


@dataclass(frozen=True)
class Candidate:
    """A peak of the integrated signal that may be a QRS complex."""

    position: int  # sample of the R-peak in the band-passed signal
    integrated_peak: float  # PEAKI in the paper
    filtered_peak: float  # PEAKF in the paper
    slope: float  # steepest slope


def find_candidates(
    integrated: Signal,
    filtered: Signal,
    slope: Signal,
    fs: int,
    params: Params = DEFAULT_PARAMS,
) -> list[Candidate]:
    """Find the peaks of the integrated signal and measure the waveform under each of them."""
    # Peaks closer than the refractory period are reduced to the highest one.
    peaks, _ = sp.find_peaks(integrated, distance=round(params.refractory_s * fs))
    reach = round(params.integration_s * fs / 2)

    candidates = []
    for peak in peaks:
        start = max(int(peak) - reach, 0)
        stop = int(peak) + reach + 1
        # Absolute value, because the main QRS wave can point downwards.
        amplitude = np.abs(filtered[start:stop])
        candidates.append(
            Candidate(
                position=start + int(np.argmax(amplitude)),
                integrated_peak=float(integrated[peak]),
                filtered_peak=float(np.max(amplitude)),
                slope=float(np.max(np.abs(slope[start:stop]))),
            )
        )
    return candidates


@dataclass
class Levels:
    """Running signal and noise peak levels of one waveform. Section "Adjusting the Thresholds"."""

    signal: float  # SPKI or SPKF
    noise: float  # NPKI or NPKF

    def threshold(self, params: Params) -> float:
        """THRESHOLD I1 or F1."""
        return self.noise + params.threshold_fraction * (self.signal - self.noise)

    def add_signal_peak(self, peak: float, weight: float) -> None:
        self.signal = weight * peak + (1 - weight) * self.signal

    def add_noise_peak(self, peak: float, weight: float) -> None:
        self.noise = weight * peak + (1 - weight) * self.noise


def learn_levels(waveform: Signal, fs: int, params: Params) -> Levels:
    """Learning phase 1: first estimate of the levels, from the first 2 seconds."""
    # The paper gives no formula. Highest value = a QRS peak; average value = the background.
    start = waveform[: round(params.learning_s * fs)]
    return Levels(signal=float(np.max(start)), noise=float(np.mean(start)))


@dataclass
class Rhythm:
    """Recent RR intervals. Section "Adjusting the Average RR Interval and Rate Limits"."""

    params: Params
    recent: list[int] = field(default_factory=list)  # for RR AVERAGE1
    accepted: list[int] = field(default_factory=list)  # for RR AVERAGE2
    is_regular: bool = True

    def average(self) -> float:
        """RR AVERAGE2."""
        return float(np.mean(self.accepted))

    def is_normal(self, rr: int) -> bool:
        average = self.average()
        return self.params.rr_low * average <= rr <= self.params.rr_high * average

    def add(self, rr: int) -> None:
        count = self.params.rr_count
        self.recent = [*self.recent, rr][-count:]
        if not self.accepted or self.is_normal(rr):
            self.accepted = [*self.accepted, rr][-count:]

        normal = [self.is_normal(interval) for interval in self.recent]
        if len(self.recent) == count:
            self.is_regular = all(normal)
        # "When the heart rate suddenly changes, the first average substitutes for the second."
        if self.is_regular or not any(normal):
            self.accepted = self.recent

    def missed_limit(self) -> float:
        """RR MISSED LIMIT: a longer gap means that a beat was probably missed."""
        if not self.accepted:
            return float("inf")
        return self.params.rr_missed * self.average()


def select_beats(
    candidates: list[Candidate],
    integrated_levels: Levels,
    filtered_levels: Levels,
    fs: int,
    params: Params = DEFAULT_PARAMS,
) -> tuple[list[Candidate], list[float]]:
    """Decide which candidates are QRS complexes, with adaptive thresholds and search-back.

    Also return the first threshold of the integrated signal at each candidate, for the figures.
    """
    beats: list[Candidate] = []
    thresholds: list[float] = []
    rejected: list[Candidate] = []  # candidates since the last beat, kept for search-back
    rhythm = Rhythm(params)

    def rhythm_ratio() -> float:
        return 1 if rhythm.is_regular else params.irregular_threshold_ratio

    def exceeds_thresholds(candidate: Candidate, ratio: float) -> bool:
        ratio *= rhythm_ratio()
        return candidate.integrated_peak > ratio * integrated_levels.threshold(
            params
        ) and candidate.filtered_peak > ratio * filtered_levels.threshold(params)

    def is_t_wave(candidate: Candidate) -> bool:
        if not beats:
            return False
        soon = candidate.position - beats[-1].position < params.t_wave_s * fs
        return soon and candidate.slope < params.t_wave_slope_ratio * beats[-1].slope

    def accept(candidate: Candidate, weight: float) -> None:
        integrated_levels.add_signal_peak(candidate.integrated_peak, weight)
        filtered_levels.add_signal_peak(candidate.filtered_peak, weight)
        if beats:
            rhythm.add(candidate.position - beats[-1].position)
        beats.append(candidate)

    for candidate in candidates:
        # Search-back: after a gap that is too long, take the highest rejected peak that
        # exceeds the second, lower threshold. Repeat in case several beats were missed.
        while beats and candidate.position - beats[-1].position > rhythm.missed_limit():
            possible = [
                c
                for c in rejected
                if exceeds_thresholds(c, params.second_threshold_ratio) and not is_t_wave(c)
            ]
            if not possible:
                break
            found = max(possible, key=lambda c: c.integrated_peak)
            accept(found, params.search_back_peak_weight)
            rejected = [c for c in rejected if c.position > found.position]

        thresholds.append(rhythm_ratio() * integrated_levels.threshold(params))
        if exceeds_thresholds(candidate, ratio=1) and not is_t_wave(candidate):
            accept(candidate, params.peak_weight)
            rejected = []
        else:
            integrated_levels.add_noise_peak(candidate.integrated_peak, params.peak_weight)
            filtered_levels.add_noise_peak(candidate.filtered_peak, params.peak_weight)
            rejected.append(candidate)

    return beats, thresholds


@dataclass(frozen=True)
class Analysis:
    """The detected beats, with the intermediate results that explain them."""

    integrated: Signal
    candidates: list[Candidate]
    thresholds: list[float]  # threshold of the integrated signal at each candidate
    beats: list[Candidate]


def analyse(ecg: Signal, fs: int, params: Params = DEFAULT_PARAMS) -> Analysis:
    """Run all stages of the detector."""
    filtered = bandpass(ecg, fs, params)
    slope = derivative(filtered, fs)
    integrated = integrate(square(slope), fs, params)
    candidates = find_candidates(integrated, filtered, slope, fs, params)

    beats, thresholds = select_beats(
        candidates,
        integrated_levels=learn_levels(integrated, fs, params),
        filtered_levels=learn_levels(np.abs(filtered), fs, params),
        fs=fs,
        params=params,
    )
    return Analysis(integrated, candidates, thresholds, beats)


def detect(ecg: Signal, fs: int, params: Params = DEFAULT_PARAMS) -> NDArray[np.int64]:
    """Return the sample index of each R-peak."""
    beats = analyse(ecg, fs, params).beats
    return np.array([beat.position for beat in beats], dtype=np.int64)
