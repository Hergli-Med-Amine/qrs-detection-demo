# 2. Use MLII, found by name; use the first channel when there is no MLII

**Facts** (read from the 48 header files):
- 46 records have an MLII channel. In record 114 it is the second channel, so taking channel 0
  everywhere would silently use the wrong lead.
- Records 102 and 104 have no MLII. Their channels are V5 and V2.

**Decision.** Look for `MLII` by name. If it is absent, use the first channel, which is V5 in both
cases.

**Consequences.**
- All 48 records can be evaluated.
- 102 and 104 are both paced records, so the results without paced records use MLII only.
- Results on all 48 records mix two leads. This must be stated next to those results.
