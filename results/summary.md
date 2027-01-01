| Detector | Records | Beats | TP | FP | FN | Se | PPV | F1 | Error rate | HR error (bpm) | HR windows compared |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Pan-Tompkins (mine) | All 48 | 109494 | 109337 | 1879 | 157 | 99.86% | 98.31% | 99.08% | 1.86% | 1.15 | 8627 / 8640 |
| Pan-Tompkins (mine) | 44 non-paced | 100733 | 100588 | 1849 | 145 | 99.86% | 98.19% | 99.02% | 1.98% | 1.21 | 7907 / 7920 |
| NeuroKit2 | All 48 | 109494 | 108255 | 1898 | 1239 | 98.87% | 98.28% | 98.57% | 2.86% | 1.73 | 8616 / 8640 |
| NeuroKit2 | 44 non-paced | 100733 | 99507 | 1896 | 1226 | 98.78% | 98.13% | 98.46% | 3.10% | 1.87 | 7896 / 7920 |

Fewer errors (FP + FN) per record: Pan-Tompkins (mine) in 23 records, NeuroKit2 in 19, equal in 6.

Non-paced means without records 102, 104, 107, 217. Matching window: ±150 ms.

Python 3.15.3, numpy 2.6.0, scipy 1.18.1, wfdb 7.2.0, neurokit2 0.3.0.
