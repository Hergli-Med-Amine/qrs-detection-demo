# 4. Evaluation protocol

## Matching rule

A detection is correct if it lies within ±150 ms of a reference beat that has no detection yet. The
limit is included: at 360 Hz, 150 ms is exactly 54 samples, and a difference of 54 is accepted.

`match_beats` walks through both sorted lists from left to right and looks at the next beat and the
next detection:
- close enough: they are a pair (true positive), move on in both lists;
- detection too early: no later beat can match it either, so it is a false positive;
- detection too late: no later detection can match this beat either, so it is a false negative.

This always finds the largest possible number of pairs. A test checks it against trying every
choice on small examples.

**Why not `wfdb.processing.compare_annotations`?** In wfdb 7.2.0 it differs from the rule in two
ways. It excludes the limit (54 samples is rejected). It also prefers the nearest detection, which
can leave a valid pair unmatched: with beats at 100 and 150 and detections at 130 and 200, it finds
one pair where two are possible.

## Metrics

Overall metrics come from the summed TP, FP and FN. Averaging percentages would give a short or
easy record the same weight as a long or difficult one.

## Heart rate

Each recording is cut into consecutive 10 s windows. The heart rate of a window is 60 divided by
the mean time between its beats, in seconds. The error is the mean absolute difference between the
detected and the reference heart rate.

- The mean is used, not the median, because a median would hide missed and extra beats.
- A window needs two beats in both lists, otherwise it has no heart rate and is skipped. A detector
  that finds nothing could therefore look good, so the number of compared windows is always
  reported with the error.

## What is scored

- The whole recording, from the first to the last sample. There is no learning period left out.
- The ventricular flutter in record 207 is included. It has no reference beats
  ([ADR 3](0003-beat-annotations.md)), so every detection there counts as a false positive, except
  within 150 ms of a beat at its edges. This lowers the PPV of record 207 and must be stated next to
  the results.
