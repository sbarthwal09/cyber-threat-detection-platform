# Score calibration

The dashboard displays model scores directly. This report measures how closely those
scores match observed outcomes on the official test set, and what isotonic calibration
would change. Calibrators were fitted on the 25,195-row validation split; the deployed
bundle was not modified.

Test rows: 22,544. Lower Brier and ECE are better; accuracy is unchanged
by a monotonic calibration unless it changes the argmax.

| Task | Brier (raw) | Brier (calibrated) | ECE (raw) | ECE (calibrated) | Accuracy (raw) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Binary | 0.3583 | 0.3595 | 0.1766 | 0.1832 | 0.8056 |
| Five-class | 0.3848 | 0.4090 | 0.1883 | 0.2019 | 0.7845 |

![Reliability curves](figures/calibration.png)

## Reading the result

Isotonic fitting does not reduce the binary expected calibration error (0.1766 to 0.1832). The five-class scores remain much harder to calibrate because R2L and U2R are rare and are often assigned to the wrong category.

The deployed app keeps the raw scores so the reported metrics and the live dashboard stay
consistent. A production deployment that needs honest probabilities should fit calibration
on a held-out split and re-evaluate the cascade before switching the bundle.
