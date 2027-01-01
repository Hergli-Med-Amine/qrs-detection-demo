# 3. Which annotations count as beats

**Decision.** `BEAT_SYMBOLS` in `data.py` holds the 19 symbols that mark one heartbeat. It is WFDB's
own "is this a QRS?" table (`isqrs` in
[`ecgmap.h`](https://github.com/bemoody/wfdb/blob/master/lib/ecgmap.h)) with one change: `!` is
removed.

**Why remove `!`?** It marks a ventricular flutter wave. During flutter the ECG is a continuous
oscillation with no separate QRS complexes, so there is no R-peak to find. Only record 207 has
these annotations: 472 of them, according to the
[MIT-BIH directory](https://physionet.org/files/mitdb/1.0.0/mitdbdir/tables.htm).

**Consequence to handle in the evaluation.** The signal still contains the flutter. Detections made
there have no reference beat to match, so they count as false positives in record 207 unless the
flutter periods (marked `[` to `]`) are left out. That choice belongs to the evaluation protocol.
