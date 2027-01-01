"""Measure the causes of my detector's false positives and write results/failures.md.

This only explains the results. The detector is not changed because of it.
"""

from dataclasses import replace
from pathlib import Path

import wfdb

from qrs import pan_tompkins
from qrs.data import DATA_DIR, RECORD_NAMES, Record, load_record
from qrs.evaluate import Matching, Metrics, combine, compute_metrics, match_beats

RESULTS_FILE = Path("results/failures.md")

NO_HALVING = replace(pan_tompkins.DEFAULT_PARAMS, irregular_threshold_ratio=1.0)


def run(record: Record, params: pan_tompkins.Params) -> Matching:
    detected = pan_tompkins.detect(record.signal, record.fs, params)
    return match_beats(record.beat_samples, detected, record.fs)


def count_in_flutter(record_name: str, matching: Matching) -> int:
    """Count the false positives between the "[" and "]" annotations of a record."""
    annotation = wfdb.read_annotations(str(DATA_DIR / record_name), annotator="atr")
    marks = list(zip(annotation.sample, annotation.symbol, strict=True))
    starts = [sample for sample, symbol in marks if symbol == "["]
    ends = [sample for sample, symbol in marks if symbol == "]"]
    return sum(
        int(((matching.false_positives >= start) & (matching.false_positives <= end)).sum())
        for start, end in zip(starts, ends, strict=True)
    )


def table_row(label: str, before: Metrics, after: Metrics) -> str:
    cells = [f"{m.fp} | {m.fn} | {m.sensitivity:.2%} | {m.ppv:.2%}" for m in (before, after)]
    return f"| {label} | {' | '.join(cells)} |"


def main() -> None:
    paper: dict[str, Matching] = {}
    no_halving: dict[str, Matching] = {}
    for name in RECORD_NAMES:
        record = load_record(name)
        paper[name] = run(record, pan_tompkins.DEFAULT_PARAMS)
        no_halving[name] = run(record, NO_HALVING)

    rows = [
        table_row(name, compute_metrics(paper[name]), compute_metrics(no_halving[name]))
        for name in ("108", "207", "105", "203")
    ]
    overall = [combine(map(compute_metrics, m.values())) for m in (paper, no_halving)]
    flutter = count_in_flutter("207", paper["207"])

    RESULTS_FILE.parent.mkdir(exist_ok=True)
    RESULTS_FILE.write_text(
        "\n".join(
            [
                f"Record 207: {flutter} of {len(paper['207'].false_positives)} false positives of "
                "my Pan-Tompkins are inside ventricular flutter.",
                "",
                "Effect of the paper's rule that halves the thresholds when the rhythm is "
                "irregular (explanation only, the detector keeps the rule):",
                "",
                "| Record | FP, with rule | FN | Se | PPV | FP, without rule | FN | Se | PPV |",
                "|---|--:|--:|--:|--:|--:|--:|--:|--:|",
                *rows,
                table_row("All 48", *overall),
                "",
            ]
        )
    )


if __name__ == "__main__":
    main()
