# 5. Run NeuroKit2 with its default settings

**Decision.** `neurokit_ref.py` calls `nk.ecg_clean` and `nk.ecg_peaks` with their default method
and no other option than the sampling rate. It is the reference, so it is used the way a new user
would use it, and nothing is adjusted to the test records.

**How the default method works** (read from the NeuroKit2 0.3.0 source):
1. Clean: 0.5 Hz high-pass filter, then a filter against mains noise.
2. Compute the steepness of the signal (absolute gradient) and smooth it over 0.1 s.
3. Mark a QRS wherever this is above 1.5 times its own average over 0.75 s.
4. In each marked zone, keep the most prominent positive peak.

**Limits that follow from the defaults.**
- Two peaks must be more than 0.3 s apart. The code starts counting at sample 0, so a beat in the
  first 0.3 s of a recording is always lost. This is one missed beat in 18 of the 48 records.
- The mains filter targets 50 Hz. These recordings were made in the United States, where mains is
  60 Hz. The effect of this on the results is not measured.
