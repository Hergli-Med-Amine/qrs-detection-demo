# Failure analysis

The segments were picked to show each problem clearly, so they are worse than the average of the
recording. Counts per record are in [`results/metrics.csv`](../results/metrics.csv), and the
measurements of the causes are in [`results/failures.md`](../results/failures.md).

**How to read the figures.** Top: the ECG. Middle: the cardiologists' annotations (N = normal beat,
A = atrial premature beat), then the result of each detector. Bottom: the integrated signal of my
Pan-Tompkins, with the threshold that a peak has to exceed.

## Clean signal: record 100, 0:00

![Record 100](../figures/clean.png)

Both detectors find every beat, except the first one for NeuroKit2, which always ignores the first
0.3 s of a recording ([ADR 5](adr/0005-neurokit2-defaults.md)).

## P-waves detected as beats: record 108, 28:54

![Record 108](../figures/p_waves.png)

The P-waves are tall and the QRS complexes are small, so the P-waves also exceed my low threshold
and are counted as extra beats.

- The paper reports the same problem for this recording.
- The trigger is the paper's rule that halves the thresholds when the rhythm is irregular. Each
  accepted P-wave makes the rhythm look more irregular, so the thresholds stay low. Without this
  rule, most of these false positives disappear.
- NeuroKit2 often takes the P-wave instead of the QRS. It keeps the most prominent upward peak, and
  these QRS complexes point downwards.

## Ventricular flutter: record 207, 26:19

![Record 207](../figures/flutter.png)

During flutter the ECG is one continuous oscillation without separate QRS complexes, so there is no
beat to find, and every detection is a false positive.

- Almost all false positives of my detector in this record are inside flutter.
- NeuroKit2 makes fewer detections here, but it misses many more real beats in the rest of the
  record.
- A QRS detector cannot solve this alone. The flutter has to be recognised first.

## Noise and artefact: record 105, 22:00

![Record 105](../figures/artefact.png)

The artefacts are as large and as steep as the QRS complexes, so a detector based on slope and
amplitude cannot tell them apart.

- PhysioNet's [notes](https://physionet.org/files/mitdb/1.0.0/mitdbdir/records.htm#105) describe this
  record as dominated by "high-grade noise and artifact", and list noise at 22:02.
- My detector finds every beat here but adds false ones. NeuroKit2 adds none but misses beats.

## T-waves detected as beats, NeuroKit2 only: record 113, 0:06

![Record 113](../figures/t_waves.png)

The T-waves are unusually tall and NeuroKit2 counts them as beats, while my detector rejects them
because their slope is small: in the integrated signal they almost disappear.

## What would help, and why I did not do it

Removing the halving rule would improve my overall PPV and F1 on this database, but it would miss
more beats, mostly in record 203. I did not remove it. That choice would be made by looking at the
test results, so the better score would no longer be an honest test. It would have to be decided on
other recordings.
