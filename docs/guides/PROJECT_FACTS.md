# Project facts

**Cyber Threat Detection Platform** · Network intrusion detection
**CSE4-G11** · Final-year B.Tech CSE minor project · Uttaranchal University

## Architecture and modules

The platform has one detection module with a shared prediction path for CSV uploads and test-set replay. FastAPI loads both fitted pipelines at startup. Predictions and any alerts are committed to SQLite together. The frontend polls the API once a second so the dashboard updates during the demo.

```mermaid
flowchart LR
    A["NSL-KDD training file"] --> B["Clean and split"]
    B --> C["Fit preprocessing and four classifiers per task"]
    C --> D["Select by validation F1"]
    D --> E["Joblib bundle: binary and five-class winners"]
    D --> F["Official test scores and plots"]
    G["CSV upload or test-set replay"] --> H["FastAPI inference"]
    E --> H
    H --> I["Binary decision and attack category"]
    I --> J["SQLite predictions and alerts"]
    J --> K["HTML and Chart.js dashboard"]
```

| Folder | Role |
| --- | --- |
| `ml/` | Dataset verification, cleaning, feature transformation, model comparison, plots, and shared prediction logic |
| `backend/` | FastAPI routes, input validation, model loading, timed replay, and SQLAlchemy storage |
| `frontend/` | Overview and upload views in HTML, CSS, JavaScript, and vendored Chart.js |
| `data/` | Dataset attribution and raw downloads, demo CSV, and local SQLite data |
| `artifacts/` | Saved preprocessing and two selected model pipelines |
| `docs/` and `tests/` | Measured outcomes, teaching material, and repeatable checks |

## Dataset and preprocessing

**NSL-KDD** contains **148,517** connection records across the official 125,973-row `KDDTrain+.txt` and 22,544-row `KDDTest+.txt`. The Canadian Institute for Cybersecurity at the University of New Brunswick publishes the dataset. The project fetched the two files from a pinned mirror and verified their SHA-256 hashes. [Official dataset page](https://www.unb.ca/cic/datasets/nsl.html) · [Mirror and file hashes](../../data/README.md) · [Dataset paper](https://ieeexplore.ieee.org/document/5356528)

| Dataset split | Total | Normal | DoS | Probe | R2L | U2R |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fit | 100,778 | 53,874 | 36,741 | 9,325 | 796 | 42 |
| Validation | 25,195 | 13,469 | 9,186 | 2,331 | 199 | 10 |
| Test | 22,544 | 9,711 | 7,458 | 2,421 | 2,754 | 200 |

The input has 38 numeric features and three categorical fields (`protocol_type`, `service`, `flag`). Main signals include `duration` in seconds, `src_bytes` and `dst_bytes` by direction, connection status, login activity, and recent connection counts and error rates. The label and difficulty fields stay outside the input. The fit/validation division is stratified by the five-class label, uses an 80/20 split of the full training file, and fixes seed 42.

Cleaning checks field names and values. The model pipelines fit one-hot encoding and numeric standardization on the fit subset. Each model uses inverse-frequency sample weights computed separately for the binary and five-class tasks. The official test file stays outside model selection. [Feature glossary](LEARNING_GUIDE.md#how-to-read-one-nsl-kdd-row)

## Model comparison

Validation F1 selected both XGBoost pipelines even though the Decision Tree had the highest binary F1 on the official test set. Binary precision, recall and F1 refer to Attack. Five-class precision, recall and F1 are macro averages. [Full-precision metrics](../metrics.json)

### Binary classification

Selected on validation F1 as **XGBoost**.

| Model | Validation F1 | Test Accuracy | Test Precision | Test Recall | Test F1 | Test ROC-AUC |
| --- | --- | --- | --- | --- | --- | --- |
| Logistic Regression | 0.9687 | 0.7534 | 0.9151 | 0.6248 | 0.7426 | 0.8290 |
| Decision Tree | 0.9975 | 0.8245 | 0.9254 | 0.7523 | 0.8299 | 0.8658 |
| Random Forest | 0.9980 | 0.7632 | 0.9673 | 0.6045 | 0.7440 | 0.9656 |
| XGBoost | 0.9988 | 0.8056 | 0.9694 | 0.6800 | 0.7993 | 0.9635 |

### Five-class classification

Selected on validation F1 as **XGBoost**.

| Model | Validation F1 | Test Accuracy | Test Precision | Test Recall | Test F1 |
| --- | --- | --- | --- | --- | --- |
| Logistic Regression | 0.6914 | 0.7948 | 0.6848 | 0.6051 | 0.6041 |
| Decision Tree | 0.8408 | 0.7634 | 0.6557 | 0.5320 | 0.5411 |
| Random Forest | 0.9565 | 0.7457 | 0.7560 | 0.4842 | 0.4972 |
| XGBoost | 0.9703 | 0.7845 | 0.8134 | 0.5432 | 0.5686 |

### Dashboard cascade

The binary decision gates the category displayed by the app. Its five-category
test accuracy is 0.7877 and macro F1 is 0.5457.
See the standalone results above for performance of the five-class model by itself.

## Verified stack

| Component | Version |
| --- | --- |
| Python | 3.11.18 |
| SQLite | 3.53.1 |
| fastapi | 0.116.2 |
| uvicorn | 0.35.0 |
| python-multipart | 0.0.20 |
| python-dotenv | 1.1.1 |
| SQLAlchemy | 2.0.43 |
| pandas | 2.2.3 |
| numpy | 2.2.6 |
| scikit-learn | 1.6.1 |
| joblib | 1.4.2 |
| matplotlib | 3.10.1 |
| pytest | 8.4.2 |
| httpx | 0.28.1 |
| XGBoost | 3.0.5 |
| Chart.js | 4.4.9 |
| Browser frontend | HTML5, CSS, and plain JavaScript |

## Generated figures

- [Binary confusion matrices](../figures/binary_confusion_matrices.png)
- [Five-class confusion matrices](../figures/multiclass_confusion_matrices.png)
- [Binary ROC curves](../figures/binary_roc.png)
- [Binary XGBoost feature importance](../figures/binary_feature_importance.png)
- [Five-class XGBoost feature importance](../figures/multiclass_feature_importance.png)

## API endpoints

| Method and route | Purpose |
| --- | --- |
| `GET /` | Dashboard with Overview and CSV upload views |
| `GET /static/{path}` | Local CSS, JS, and Chart.js assets |
| `GET /api/health` | App, model and replay readiness |
| `GET /api/stats` | Connection totals, categories, severity and the last ten one-minute alert bins |
| `GET /api/alerts` | Alerts filtered by `severity`, `category`, `since`, and `until`. Accepts `limit` from 1 to 200. |
| `POST /api/predict/csv` | Multipart CSV in the `file` field. Returns results and records predicted attacks. |
| `GET /api/demo.csv` | The benchmark-derived demonstration CSV |
| `GET /api/replay` | Replay phase, processed rows and selected total |
| `POST /api/replay/start` | Analyze the first `count` test records, one every 1.5 seconds. The JSON body can set `count` from 1 to 200. |
| `POST /api/replay/stop` | Stop the current replay |
| `GET /docs`, `GET /redoc`, `GET /openapi.json` | FastAPI's generated API reference and schema |

## Limitations and future scope

- NSL-KDD is a historical benchmark. Modern networks may use services, protocols, and traffic patterns absent from it. Some NSL-KDD fields require precomputed connection or content features.
- U2R had 42 fitting examples. In the deployed cascade, U2R recall was **4.50%** and R2L recall was **10.82%** on the official test set. The demo CSV was selected to illustrate categories and represents five individual successes.
- The model scores are uncalibrated. A displayed 90% confidence represents the fitted model’s score. Measuring how often that score corresponds to a correct prediction would require calibration. Feature importance describes the model’s split usage.
- This classroom deployment uses one process, local SQLite, and a single replay session. Severity is a simple category mapping for the demo. Analysts would need additional context to prioritize real incidents.
- Future scope includes **phishing detection**, **log analysis**, and **real packet capture** with authorized collection and feature extraction. A modern labeled dataset and improved evaluation of rare attacks would be priorities for extending this detector.

## Viva questions

1. **What problem does this solve?** It identifies likely intrusions in precomputed network connection records and displays alerts for review.
2. **What is one NSL-KDD record?** It is one network connection summarized by 41 feature values, with a separate label and difficulty field.
3. **What are the two classification tasks?** Binary classification predicts Normal or Attack. Five-class classification predicts Normal, DoS, Probe, R2L, or U2R.
4. **How do R2L and U2R differ?** R2L concerns unauthorized access from outside the system. U2R concerns increasing privileges from an existing local account.
5. **What do the two attack categories DoS and Probe describe?** DoS aims to disrupt service availability. A Probe surveys hosts and services.
6. **How do you handle categorical columns?** A one-hot encoder fitted on training rows gives known protocol, service, and flag values their own indicator columns.
7. **Why scale numeric data?** Standardization makes columns with different units more comparable for Logistic Regression. The tree candidates use the same numeric transformation for pipeline consistency.
8. **How did you avoid test leakage?** The official test file was kept separate. The preprocessing and class weights were learned on fit rows and model selection used validation F1.
9. **How did you deal with rare categories?** Inverse-frequency sample weights increase their influence during fitting. We report macro F1 and per-class recall to show their performance.
10. **Why did you deploy XGBoost for both tasks?** It had the highest validation F1 in both comparisons. The Decision Tree had the higher test F1 for binary classification, which we report separately.
11. **How do precision and recall affect a security team?** Low precision increases false alarms. Low recall leaves more real attacks unnoticed.
12. **What does the binary winner's confusion matrix say?** It correctly detected 8,726 attacks, missed 4,107 attacks, correctly accepted 9,436 normal records, and flagged 275 normal records.
13. **What is ROC-AUC?** It summarizes how well the model ranks attacks above normal rows across thresholds. The binary XGBoost ROC-AUC was 0.9635.
14. **How is an alert created and assigned severity?** A binary Attack creates one linked alert. The selected attack category sets severity. Probe is Low, DoS is Medium, and R2L and U2R are High.
15. **What makes the alerts appear live?** A background task sends one stored test row through inference every 1.5 seconds, and the dashboard polls SQLite-backed API responses.
