# qrs-detection-demo

QRS detection on the MIT-BIH Arrhythmia Database: my own Pan-Tompkins (1985) implementation
compared with NeuroKit2, both evaluated against the cardiologists' beat annotations.

**Status:** the data loader, the evaluation and the NeuroKit2 reference are done. My Pan-Tompkins
detector is not written yet. Current results: [`results/summary.md`](results/summary.md) (overall)
and [`results/metrics.csv`](results/metrics.csv) (per record).

## How to run

Install [uv](https://docs.astral.sh/uv/), then:

```bash
make all
```

This installs the dependencies, downloads the 48 records into `data/`, and regenerates
`results/` and `figures/`.
`make lint`, `make typecheck` and `make test` run the checks.

## Data and annotation handling

- **Database:** [MIT-BIH Arrhythmia Database 1.0.0](https://physionet.org/content/mitdb/1.0.0/),
  48 two-channel ambulatory ECG recordings of about half an hour each, sampled at 360 Hz, with beat
  annotations reviewed by experts.
- **Lead:** MLII, found by name. Records 102 and 104 have no MLII, so V5 is used
  ([ADR 2](docs/adr/0002-lead-selection.md)).
- **Beats:** only annotations that mark a beat are kept. The list is `BEAT_SYMBOLS` in
  [`data.py`](src/qrs/data.py). Rhythm changes, noise markers and ventricular flutter waves (`!`)
  are dropped ([ADR 3](docs/adr/0003-beat-annotations.md)).
- **Source:** PhysioNet's AWS copy, version 1.0.0, with checksums
  ([ADR 1](docs/adr/0001-data-source.md)).

The first 10 seconds of record 100, with the annotations on the R-peaks (N = normal beat,
A = atrial premature beat):

![10 s of record 100 with its annotations](figures/record_100_annotations.png)

## Evaluation protocol

- **Matching:** a detection is a true positive (TP) if it lies within ±150 ms of a reference beat
  that has no detection yet. Other detections are false positives (FP), and reference beats without
  a detection are false negatives (FN).
- **Metrics:** sensitivity = TP / (TP + FN), positive predictive value = TP / (TP + FP), F1, and
  detection error rate = (FP + FN) / reference beats. Overall values use the summed counts of all
  records.
- **Heart rate:** mean absolute error over 10-second windows.
- **Record 207:** its ventricular flutter has no reference beats but stays in the score, so
  detections there count as false positives.

The reasons are in [ADR 4](docs/adr/0004-evaluation-protocol.md).
