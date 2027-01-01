| Detector | Records | Beats | TP | FP | FN | Se | PPV | F1 | Error rate | HR error (bpm) | HR windows compared |
|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| NeuroKit2 | All 48 | 109494 | 108255 | 1898 | 1239 | 98.87% | 98.28% | 98.57% | 2.86% | 1.73 | 8616 / 8640 |
| NeuroKit2 | 44 non-paced | 100733 | 99507 | 1896 | 1226 | 98.78% | 98.13% | 98.46% | 3.10% | 1.87 | 7896 / 7920 |

Non-paced means without records 102, 104, 107, 217. Matching window: ±150 ms.

Python 3.15.3, numpy 2.6.0, scipy 1.18.1, wfdb 7.2.0, neurokit2 0.3.0.
