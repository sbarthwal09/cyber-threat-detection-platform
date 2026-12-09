# Learning guide

## What does an intrusion detection system do?

An intrusion detection system (IDS) looks for signs of suspicious activity and alerts a person who can investigate. Imagine a campus gate attendant looking at a visitor log. The attendant sees how long visitors stayed, what they accessed, and whether attempts to enter were rejected. A pattern might warrant an alert. Here, each log entry is a network connection record. The model learns from examples with known outcomes and predicts a class for a new row. FastAPI and SQLite turn that prediction into a dashboard entry and, for predicted attacks, an alert.

## What are the five categories?

| Category | Meaning | Analogy |
| --- | --- | --- |
| Normal | Expected connection activity in the labeled benchmark. | A student enters a lab during a regular session. |
| DoS, denial of service | Activity intended to make a service unavailable to its legitimate users. | A hallway becomes so crowded that students cannot reach class. |
| Probe | Reconnaissance or surveying of systems and services. | A visitor checks many doors to see which buildings are open. |
| R2L, remote to local | Someone outside a system gains local access they were not authorized to have. | A person outside a building gets inside with someone else's student ID. |
| U2R, user to root | Someone with ordinary local access gains administrator privileges. | A student already in the lab gains the permissions of the lab administrator. |

The R2L question is “Did someone outside gain local access?” The U2R question is “Did someone who already had ordinary access gain higher privileges?” The project uses the dataset's named attack labels to group examples into these categories. [NSL-KDD dataset](https://www.unb.ca/cic/datasets/nsl.html)

## How to read one NSL-KDD row

Think of one row as a form with sections for the connection, activity within it, and what has been happening nearby. The two extra fields are the original outcome (`label`) and how many benchmark learners correctly classified that record (`difficulty`). Model inputs contain only the 41 features. [Dataset and difficulty description](https://www.unb.ca/cic/datasets/nsl.html) · [Original feature descriptions](https://kdd.ics.uci.edu/databases/kddcup99/task.html)

### Basic connection details

| Feature | What it tells you |
| --- | --- |
| `duration` | Connection length in seconds. |
| `protocol_type` | How the computers communicate, such as TCP, UDP, or ICMP. |
| `service` | The destination's type of network service, such as HTTP or FTP. |
| `flag` | Connection outcome or status, such as successful completion or rejection. |
| `src_bytes` | Bytes sent from source to destination. |
| `dst_bytes` | Bytes sent from destination to source. |
| `land` | Whether the source and destination use the same host and port. |
| `wrong_fragment` | Count of incorrectly formed fragments. |
| `urgent` | Count of urgent packets. |

### Content and login signals

| Feature | What it tells you |
| --- | --- |
| `hot` | Count of predefined suspicious or sensitive activity indicators. |
| `num_failed_logins` | Failed login attempts in the connection. |
| `logged_in` | Whether login succeeded. |
| `num_compromised` | Count of benchmark indicators that suggest compromised activity. |
| `root_shell` | Whether a command shell with administrator privileges was obtained. |
| `su_attempted` | Whether an attempt to switch to root was recorded. |
| `num_root` | Count of root-level accesses. |
| `num_file_creations` | Count of file creation operations. |
| `num_shells` | Count of shell prompts recorded. |
| `num_access_files` | Count of operations on access-control files. |
| `num_outbound_cmds` | Count of outbound commands recorded in an FTP session. |
| `is_host_login` | Whether the login belonged to the benchmark's host-login list. |
| `is_guest_login` | Whether the login was a guest login. |

### Recent activity within two seconds

A rate is a fraction. For example, `0.75` means three quarters of the relevant connections. SYN errors refer to problems setting up a connection. REJ errors refer to rejected connections.

| Feature | What it tells you |
| --- | --- |
| `count` | Recent connections to the same destination host. |
| `srv_count` | Recent connections to the same service. |
| `serror_rate` | SYN error rate among same-host connections. |
| `srv_serror_rate` | SYN error rate among same-service connections. |
| `rerror_rate` | Rejection rate among same-host connections. |
| `srv_rerror_rate` | Rejection rate among same-service connections. |
| `same_srv_rate` | Share of same-host connections using the current service. |
| `diff_srv_rate` | Share of same-host connections using other services. |
| `srv_diff_host_rate` | Share of same-service connections going to other hosts. |

### Destination history

These features use a connection-history window. The window is like a visitor register where you look back over entries instead of checking only the last two seconds. NSL-KDD already provides these features. [KDD task description](https://kdd.ics.uci.edu/databases/kddcup99/task.html)

| Feature | What it tells you |
| --- | --- |
| `dst_host_count` | Historical connection count for the destination host. |
| `dst_host_srv_count` | Historical count for the destination service. |
| `dst_host_same_srv_rate` | Share of destination-host history using the current service. |
| `dst_host_diff_srv_rate` | Share of destination-host history using other services. |
| `dst_host_same_src_port_rate` | Share of destination-host history using the same source port. |
| `dst_host_srv_diff_host_rate` | Share of service history going to other destination hosts. |
| `dst_host_serror_rate` | SYN error rate in the destination-host history. |
| `dst_host_srv_serror_rate` | SYN error rate in the destination-service history. |
| `dst_host_rerror_rate` | Rejection rate in the destination-host history. |
| `dst_host_srv_rerror_rate` | Rejection rate in the destination-service history. |

## Why these four models?

| Model | How it works and why we compared it |
| --- | --- |
| Logistic Regression | A weighted checklist turns features into class scores. It is an interpretable linear baseline, and numeric scaling helps the optimizer fit weights for features in different units. |
| Decision Tree | It asks a series of yes-or-no questions about feature values. A single tree is easy to explain and can capture interactions between fields, but deep trees can memorize the fit set. |
| Random Forest | It combines many trees trained on resampled records with randomized feature choices. Averaging gives a comparison against the variability of one tree. |
| XGBoost | It adds small trees in sequence to improve on the current ensemble's predictions under a training loss. It provides a practical boosted-tree comparison for tabular data. |

## How the pipeline flows

1. **Load and clean.** Verify the two dataset checksums. Read the 41 fields, normalize categorical strings, and reject malformed input. Map the original labels into the two tasks.
2. **Split.** Keep the entire official test file aside. Split the official training file into fit and validation subsets while preserving class proportions. It is like studying with one question bank, choosing a study method with a practice exam, and assessing that choice with a separate final exam.
3. **Encode and scale.** One-hot encoding gives each known categorical value its own yes/no indicator. Scaling centers numeric columns and divides by their training spread. The fitted transformations use fit rows only and travel with each model.
4. **Handle imbalance.** Give rarer classes more weight in the loss. One U2R row counts more than one Normal row during fitting. This helps the learner pay attention to rare cases even though it sees few of them.
5. **Train, select, and assess.** Fit four models for each task using the same split. Pick the best validation F1 within each task, then run all candidates on the test file. The saved pipelines are the two validation winners.
6. **Serve and alert.** CSV and replay both feed the saved pipelines. Binary output decides if an attack alert is created. An attack uses the five-class model's leading attack category. SQLite stores the result and alert together, and the page polls for changes.

## How to explain the metrics

- **Accuracy** is the share of all records classified correctly. A high score can hide errors on rare classes.
- **Precision** asks “Of the connections I flagged as attacks, how many really were attacks?” Low precision makes staff investigate more false alarms.
- **Recall** asks “Of all real attacks, how many did I detect?” Low recall means more missed attacks.
- **F1** is the harmonic mean of precision and recall. It is high when both are high. For five classes, macro F1 calculates one F1 per class and averages them equally.
- **ROC-AUC** measures how well the binary attack score ranks attacks above normal records across thresholds. The alert counts on the dashboard use the model's actual binary decision.
- **Confusion matrix** places true labels in rows and predictions in columns. The diagonal contains correct decisions. In the binary matrix, Normal → Attack is a false positive, and Attack → Normal is a missed attack.
- **Feature importance** summarizes which input features drove splits or contributed to coefficients, depending on the model. The plots sum one-hot levels back to their original feature. The value describes the fitted model's use of a feature.
- **Calibration** asks whether a displayed confidence matches how often that decision is correct. A model can rank well and still be overconfident. The [calibration report](../calibration.md) compares raw and fitted scores; the app shows the raw model output.

For a concrete example, suppose there are 10 real attacks. The model flags 8 rows and 6 are real attacks. Precision is 6 ÷ 8 = 75%. Recall is 6 ÷ 10 = 60%. Staff investigate 2 false alarms and 4 real attacks are missed. These are teaching numbers. [Measured NSL-KDD results](../results.md)
