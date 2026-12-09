# Selected-model stability

Five stratified folds over the 125,973 official training rows (seed 42).
Each fold refits the preprocessing and the selected XGBoost settings. The official test
file is not used here, and the deployed bundle is unchanged.

| Task | Accuracy | Precision | Recall | F1 |
| --- | ---: | ---: | ---: | ---: |
| Binary (Attack) | 0.9987 ± 0.0001 | 0.9990 ± 0.0002 | 0.9983 ± 0.0004 | 0.9987 ± 0.0001 |
| Five-class (macro) | 0.9989 ± 0.0002 | 0.9276 ± 0.0276 | 0.9692 ± 0.0304 | 0.9433 ± 0.0211 |

Values are mean ± sample standard deviation across folds. These folds share the
training distribution, so they score much higher than the official test set. NSL-KDD's
test file contains different attack mixes and patterns; the gap is expected and is why
the official test scores in [results.md](results.md) remain the reported benchmark.
The small fold spread supports the original validation-based choice.
