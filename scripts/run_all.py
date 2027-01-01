"""Run every detector on every record and write results/metrics.csv and results/summary.md."""

import platform
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd

from qrs import neurokit_ref, pan_tompkins
from qrs.data import PACED_RECORDS, RECORD_NAMES, Record, load_record
from qrs.evaluate import Metrics, combine, compute_metrics, heart_rate_error, match_beats

RESULTS_DIR = Path("results")

DETECTORS = {"Pan-Tompkins (mine)": pan_tompkins.detect, "NeuroKit2": neurokit_ref.detect}

LIBRARIES = ["numpy", "scipy", "wfdb", "neurokit2"]


def evaluate_record(record: Record, detector_name: str) -> dict[str, object]:
    """Run one detector on one record and return one row of metrics.csv."""
    detected = DETECTORS[detector_name](record.signal, record.fs)
    metrics = compute_metrics(match_beats(record.beat_samples, detected, record.fs))
    heart_rate = heart_rate_error(record.beat_samples, detected, record.fs, len(record.signal))
    return {
        "detector": detector_name,
        "record": record.name,
        "lead": record.lead,
        "paced": record.name in PACED_RECORDS,
        "reference_beats": len(record.beat_samples),
        "tp": metrics.tp,
        "fp": metrics.fp,
        "fn": metrics.fn,
        "sensitivity": metrics.sensitivity,
        "ppv": metrics.ppv,
        "f1": metrics.f1,
        "detection_error_rate": metrics.detection_error_rate,
        "hr_mae_bpm": heart_rate.mae_bpm,
        "hr_windows_compared": heart_rate.windows_compared,
        "hr_windows_total": heart_rate.windows_total,
    }


def summary_row(rows: pd.DataFrame, detector_name: str, record_set: str) -> str:
    """Return one line of the summary table: overall metrics over the given rows."""
    overall = combine(
        Metrics(tp, fp, fn) for tp, fp, fn in zip(rows["tp"], rows["fp"], rows["fn"], strict=True)
    )
    # Weighted by the number of windows, so this is the mean over all compared windows.
    hr_mae = np.average(rows["hr_mae_bpm"], weights=rows["hr_windows_compared"])
    cells = [
        detector_name,
        record_set,
        str(rows["reference_beats"].sum()),
        str(overall.tp),
        str(overall.fp),
        str(overall.fn),
        f"{overall.sensitivity:.2%}",
        f"{overall.ppv:.2%}",
        f"{overall.f1:.2%}",
        f"{overall.detection_error_rate:.2%}",
        f"{hr_mae:.2f}",
        f"{rows['hr_windows_compared'].sum()} / {rows['hr_windows_total'].sum()}",
    ]
    return "| " + " | ".join(cells) + " |"


def compare_records(results: pd.DataFrame) -> str:
    """Count in how many records each detector makes fewer errors."""
    errors = results.assign(errors=results["fp"] + results["fn"]).pivot(
        index="record", columns="detector", values="errors"
    )
    mine, reference = errors["Pan-Tompkins (mine)"], errors["NeuroKit2"]
    return (
        f"Fewer errors (FP + FN) per record: Pan-Tompkins (mine) in {(mine < reference).sum()} "
        f"records, NeuroKit2 in {(reference < mine).sum()}, equal in {(mine == reference).sum()}."
    )


def write_summary(results: pd.DataFrame) -> str:
    """Return the content of summary.md."""
    lines = [
        "| Detector | Records | Beats | TP | FP | FN | Se | PPV | F1 | Error rate "
        "| HR error (bpm) | HR windows compared |",
        "|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|",
    ]
    for detector_name, rows in results.groupby("detector", sort=False):
        non_paced = rows[~rows["paced"]]
        lines.append(summary_row(rows, str(detector_name), f"All {len(rows)}"))
        lines.append(summary_row(non_paced, str(detector_name), f"{len(non_paced)} non-paced"))

    versions = ", ".join(f"{library} {version(library)}" for library in LIBRARIES)
    lines += [
        "",
        compare_records(results),
        "",
        f"Non-paced means without records {', '.join(sorted(PACED_RECORDS))}. "
        "Matching window: ±150 ms.",
        "",
        f"Python {platform.python_version()}, {versions}.",
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    rows = []
    for name in RECORD_NAMES:
        print(f"Record {name}")
        record = load_record(name)
        rows += [evaluate_record(record, detector_name) for detector_name in DETECTORS]
    results = pd.DataFrame(rows)

    RESULTS_DIR.mkdir(exist_ok=True)
    results.to_csv(RESULTS_DIR / "metrics.csv", index=False, float_format="%.6f")
    (RESULTS_DIR / "summary.md").write_text(write_summary(results))


if __name__ == "__main__":
    main()
