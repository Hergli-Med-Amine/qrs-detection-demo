# Published results to compare with

There is no single "best possible" score, because studies use different matching windows, leads and
exclusions. These are the results I could read at the source.

| Detector | Se | PPV | Protocol | Source |
|---|--:|--:|---|---|
| Pan-Tompkins, original | 99.75% | 99.54% | 48 recordings, channel 1, matching window not stated | [1], computed from Table I (see below) |
| Pan-Tompkins, re-implemented | 99.17% | 99.15% | 48 records, lead II, ±100 ms | [2], Table II |
| Pan-Tompkins++ | 99.47% | 99.60% | 48 records, lead II, ±100 ms | [2], Table II |
| Hamilton | 98.48% | 99.41% | 48 records, lead II, ±100 ms | [2], Table II |

**The original paper's numbers.** It reports 507 false positives, 277 false negatives and a failure
rate of 0.675% of 116 137 beats, which is its "99.3% correctly detected". The beats per recording in
its Table I add up to 109 809, not 116 137. I use 109 809, which gives a failure rate of 0.71%.

**Why my results are not directly comparable with the paper's.**
- It lists 4 false positives for recording 207 and does not say how ventricular flutter is handled.
  I count every detection during flutter as a false positive.
- It played the recordings from analog tape and sampled them at 200 Hz.
- It always uses channel 1. I use MLII, which is the second channel in record 114.

[1] Pan J., Tompkins W. J., "A real-time QRS detection algorithm", IEEE Trans. Biomed. Eng.,
BME-32(3), 230-236, 1985.

[2] "Pan-Tompkins++: A Robust Approach to Detect R-peaks in ECG Signals",
[arXiv:2211.03171](https://arxiv.org/abs/2211.03171).
