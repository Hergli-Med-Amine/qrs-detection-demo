# qrs-detection-demo

QRS detection on the MIT-BIH Arrhythmia Database: my own Pan-Tompkins (1985) implementation
compared with NeuroKit2, both evaluated against the cardiologists' beat annotations.

**Status:** both detectors run on all 48 records. Results: [`results/summary.md`](results/summary.md)
(overall) and [`results/metrics.csv`](results/metrics.csv) (per record). Published results to compare
with: [`docs/reference-results.md`](docs/reference-results.md). Failures:
[`docs/failure-analysis.md`](docs/failure-analysis.md).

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

The first 10 seconds of record 100, with the annotations (N = normal beat, A = atrial premature
beat) and the result of each detector:

![10 s of record 100](figures/clean.png)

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

## Method

My detector ([`pan_tompkins.py`](src/qrs/pan_tompkins.py)) follows the stages of the 1985 paper:

1. **Band-pass, 5-15 Hz:** keep the QRS, reduce baseline wander, T-waves and noise.
2. **Derivative:** measure the slope, which is steep in a QRS.
3. **Squaring:** make everything positive and emphasise steep slopes.
4. **Moving average, 150 ms:** turn each QRS into one bump.
5. **Adaptive thresholds:** accept a peak only if it is high enough in both the integrated and the
   band-passed signal. The thresholds follow the recent signal and noise peaks.
6. **Search-back:** if no beat is found for 1.66 times the average interval, look again with half the
   threshold.
7. **T-wave check:** a peak within 360 ms of a beat, with less than half its slope, is a T-wave.

Differences from the paper are in [ADR 6](docs/adr/0006-pan-tompkins-adaptation.md).
