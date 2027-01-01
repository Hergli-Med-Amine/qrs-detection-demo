# 6. How my Pan-Tompkins differs from the paper

All parameters are in `Params` (`pan_tompkins.py`). They were set from the paper before the first
run on the real records and were not changed after seeing the scores.

## Adapted to 360 Hz

| Stage | Paper (200 Hz) | Mine (360 Hz) | Why |
|---|---|---|---|
| Band-pass | Integer low-pass and high-pass filters, about 5-12 Hz | Butterworth, order 2, 5-15 Hz | The integer coefficients only give this band at 200 Hz. The paper calls 5-15 Hz the desirable band and could not reach it with its integer design. |
| Derivative | Five-point formula | Same formula | At 360 Hz it is accurate up to higher frequencies than at 200 Hz. |
| Integration | 30 samples | 54 samples | Both are 150 ms. |

## Other differences

- **Offline, not real-time.** The band-pass runs forward and backward and the integration window is
  centred, so nothing is delayed and the R-peak is easy to locate. A real-time device cannot do
  this, because it needs future samples.
- **Learning phase.** The paper says the first 2 s are used but gives no formula. I take the highest
  value as the first signal level and the average value as the first noise level.
- **Refractory period.** When two peaks of the integrated signal are less than 200 ms apart, only
  the higher one is a candidate. The paper keeps the first accepted one.
- **R-peak position.** The largest absolute value of the band-passed signal within ±75 ms of the
  integrated peak. Absolute, because some QRS complexes point downwards.
- **Sudden heart-rate change.** The paper says the first RR average "substitutes for the second one"
  without saying when. I do it when none of the last eight intervals is within the limits.

## Known weakness, kept on purpose

With an irregular rhythm the paper halves both thresholds. If a P-wave is then accepted as a beat,
the RR intervals look even more irregular, so the thresholds stay halved and more P-waves are
accepted. Record 108 shows this ([failure analysis](../failure-analysis.md)). Changing the rule because of this record would be tuning on the
test data, so it stays as the paper describes it.
