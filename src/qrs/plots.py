"""Figure helpers."""

import numpy as np
from matplotlib.figure import Figure

from qrs.data import Record

SIGNAL_COLOR = "#257de0"
TEXT_COLOR = "#191919"


def plot_annotated_segment(record: Record, start_s: float, duration_s: float) -> Figure:
    """Plot a few seconds of a record with its reference beats and their symbols."""
    start = round(start_s * record.fs)
    stop = round((start_s + duration_s) * record.fs)
    samples = np.arange(start, stop)

    figure = Figure(figsize=(11, 3.5), layout="constrained")
    axes = figure.add_subplot()
    axes.plot(samples / record.fs, record.signal[start:stop], color=SIGNAL_COLOR, linewidth=1)

    in_segment = (record.beat_samples >= start) & (record.beat_samples < stop)
    beats = record.beat_samples[in_segment]
    axes.plot(
        beats / record.fs,
        record.signal[beats],
        linestyle="none",
        marker="o",
        markersize=8,
        markerfacecolor="none",
        markeredgecolor=TEXT_COLOR,
        label="Cardiologist annotation",
    )
    for index in np.flatnonzero(in_segment):
        sample = record.beat_samples[index]
        axes.annotate(
            record.beat_symbols[index],
            (sample / record.fs, record.signal[sample]),
            xytext=(0, 7),
            textcoords="offset points",
            ha="center",
            color=TEXT_COLOR,
        )

    axes.set_title(f"MIT-BIH record {record.name}, lead {record.lead}", loc="left")
    axes.set_xlabel("Time (s)")
    axes.set_ylabel("Amplitude (mV)")
    axes.set_xlim(start_s, start_s + duration_s)
    axes.margins(y=0.15)
    axes.spines[["top", "right"]].set_visible(False)
    figure.legend(loc="outside lower right", frameon=False)
    return figure
