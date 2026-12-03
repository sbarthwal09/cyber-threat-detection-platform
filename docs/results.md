# NSL-KDD results

Figures and scores use the official 22,544-row test set. Models were selected by
validation F1 before test scoring. Binary precision, recall and F1 refer to Attack.
The five-class task averages these metrics equally across the five classes.
This table rounds to four decimals. See [metrics.json](metrics.json) for all saved
scores, per-class support, confusion matrices and the deployed cascade's test results.

## Binary classification

Selected on validation F1 as **XGBoost**.

| Model | Validation F1 | Test Accuracy | Test Precision | Test Recall | Test F1 | Test ROC-AUC |
| --- | --- | --- | --- | --- | --- | --- |
| Logistic Regression | 0.9687 | 0.7534 | 0.9151 | 0.6248 | 0.7426 | 0.8290 |
| Decision Tree | 0.9975 | 0.8245 | 0.9254 | 0.7523 | 0.8299 | 0.8658 |
| Random Forest | 0.9980 | 0.7632 | 0.9673 | 0.6045 | 0.7440 | 0.9656 |
| XGBoost | 0.9988 | 0.8056 | 0.9694 | 0.6800 | 0.7993 | 0.9635 |

## Five-class classification

Selected on validation F1 as **XGBoost**.

| Model | Validation F1 | Test Accuracy | Test Precision | Test Recall | Test F1 |
| --- | --- | --- | --- | --- | --- |
| Logistic Regression | 0.6914 | 0.7948 | 0.6848 | 0.6051 | 0.6041 |
| Decision Tree | 0.8408 | 0.7634 | 0.6557 | 0.5320 | 0.5411 |
| Random Forest | 0.9565 | 0.7457 | 0.7560 | 0.4842 | 0.4972 |
| XGBoost | 0.9703 | 0.7845 | 0.8134 | 0.5432 | 0.5686 |

## Dashboard cascade

The binary decision gates the category displayed by the app. Its five-category
test accuracy is 0.7877 and macro F1 is 0.5457.
See the standalone results above for performance of the five-class model by itself.
