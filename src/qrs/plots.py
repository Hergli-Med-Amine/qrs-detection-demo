"""Figure helpers."""

from typing import Any

import numpy as np
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from numpy.typing import NDArray

from qrs.data import Record
from qrs.evaluate import match_beats
from qrs.pan_tompkins import Analysis

SIGNAL_COLOR = "#257de0"
TEXT_COLOR = "#191919"
ERROR_COLOR = "#dc3c3d"

CORRECT: dict[str, Any] = {"marker": "o", "color": TEXT_COLOR, "linestyle": "none", "markersize": 7}
FALSE_POSITIVE: dict[str, Any] = {
    "marker": "x",
    "color": ERROR_COLOR,
    "linestyle": "none",
    "markersize": 8,
    "markeredgewidth": 2,
}
MISSED: dict[str, Any] = {**FALSE_POSITIVE, "marker": "o", "markerfacecolor": "none"}


def plot_segment(
    record: Record,
    title: str,
    start_s: float,
    duration_s: float,
    detections: dict[str, NDArray[np.int64]],
    analysis: Analysis | None = None,
) -> Figure:
    """Plot the ECG, the result of each detector and, if given, why Pan-Tompkins decided so."""
    heights = [3.0, 0.5 + 0.35 * len(detections)] + ([2.0] if analysis else [])
    figure = Figure(figsize=(11, sum(heights) + 1), layout="constrained")
    panels = figure.subplots(len(heights), sharex=True, height_ratios=heights, squeeze=False)[:, 0]

    samples = np.arange(round(start_s * record.fs), round((start_s + duration_s) * record.fs))
    panels[0].plot(samples / record.fs, record.signal[samples], color=SIGNAL_COLOR, linewidth=1)
    panels[0].set_ylabel("ECG (mV)")
    panels[0].set_title(f"Record {record.name}, {record.lead}: {title}", loc="left")
    draw_results(panels[1], record, detections)
    if analysis:
        draw_decision(panels[2], record.fs, samples, analysis)

    panels[-1].set_xlabel("Time (s)")
    panels[-1].set_xlim(start_s, start_s + duration_s)
    for panel in panels:
        panel.spines[["top", "right"]].set_visible(False)
    return figure


def draw_results(axes: Axes, record: Record, detections: dict[str, NDArray[np.int64]]) -> None:
    """Draw one row of annotation symbols, then one row of results per detector."""
    for sample, symbol in zip(record.beat_samples, record.beat_symbols, strict=True):
        axes.text(
            sample / record.fs, 0, symbol, ha="center", va="center", color=TEXT_COLOR, clip_on=True
        )
    for row, detected in enumerate(detections.values(), start=1):
        matching = match_beats(record.beat_samples, detected, record.fs)
        correct = np.setdiff1d(detected, matching.false_positives)
        for positions, style in (
            (correct, CORRECT),
            (matching.false_positives, FALSE_POSITIVE),
            (matching.false_negatives, MISSED),
        ):
            axes.plot(positions / record.fs, np.full(len(positions), row), **style)

    axes.set_yticks(range(len(detections) + 1), ["Annotations", *detections])
    axes.set_ylim(len(detections) + 0.6, -0.6)
    axes.tick_params(left=False)
    axes.legend(
        handles=[
            Line2D([], [], label="correct", **CORRECT),
            Line2D([], [], label="false positive", **FALSE_POSITIVE),
            Line2D([], [], label="missed beat", **MISSED),
        ],
        loc="upper left",
        bbox_to_anchor=(1, 1),
        frameon=False,
    )


def draw_decision(axes: Axes, fs: int, samples: NDArray[np.int64], analysis: Analysis) -> None:
    """Draw the integrated signal and the threshold that its peaks had to exceed."""
    axes.plot(samples / fs, analysis.integrated[samples], color=SIGNAL_COLOR, linewidth=1)
    axes.plot(
        [candidate.position / fs for candidate in analysis.candidates],
        analysis.thresholds,
        color=TEXT_COLOR,
        linewidth=1.5,
        linestyle="--",
        drawstyle="steps-pre",
        label="first threshold",
    )
    axes.set_ylim(0, 1.1 * analysis.integrated[samples].max())
    axes.set_ylabel("Integrated")
    axes.legend(loc="upper left", bbox_to_anchor=(1, 1), frameon=False)
