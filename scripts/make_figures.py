"""Generate every figure in figures/."""

from dataclasses import dataclass
from pathlib import Path

from qrs import neurokit_ref, pan_tompkins
from qrs.data import load_record
from qrs.plots import plot_segment

FIGURES_DIR = Path("figures")


@dataclass(frozen=True)
class Segment:
    """A part of a recording to plot."""

    file_name: str
    record: str
    title: str
    start_s: float
    duration_s: float = 10
    show_decision: bool = False  # add the integrated signal and the threshold


# Explained in docs/failure-analysis.md.
SEGMENTS = [
    Segment("clean", "100", "clean signal", start_s=0),
    Segment("p_waves", "108", "P-waves detected as beats", start_s=1734, show_decision=True),
    Segment("flutter", "207", "ventricular flutter", start_s=1579, show_decision=True),
    Segment("artefact", "105", "noise and artefact", start_s=1320, show_decision=True),
    Segment("t_waves", "113", "T-waves detected as beats", start_s=6, show_decision=True),
]


def main() -> None:
    FIGURES_DIR.mkdir(exist_ok=True)
    for segment in SEGMENTS:
        record = load_record(segment.record)
        analysis = pan_tompkins.analyse(record.signal, record.fs)
        figure = plot_segment(
            record,
            segment.title,
            segment.start_s,
            segment.duration_s,
            detections={
                "Pan-Tompkins (mine)": pan_tompkins.detect(record.signal, record.fs),
                "NeuroKit2": neurokit_ref.detect(record.signal, record.fs),
            },
            analysis=analysis if segment.show_decision else None,
        )
        figure.savefig(FIGURES_DIR / f"{segment.file_name}.png", dpi=150)


if __name__ == "__main__":
    main()
