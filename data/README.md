# NSL-KDD data

The Canadian Institute for Cybersecurity at the University of New Brunswick publishes NSL-KDD. The full text files have no header. Each row has 41 predictors, the original label, and a difficulty score. This project excludes the label and difficulty score from model inputs. The published split contains 125,973 training rows and 22,544 test rows. [UNB dataset page](https://www.unb.ca/cic/datasets/nsl.html)

Run `python -m ml.download` from the repository root. If your machine is offline, use an internet-connected machine to download the two linked files below and copy them into `data/raw/` with the exact names shown. The downloader checks SHA-256 against the checked revision and is safe to rerun.

| Local path | Download | SHA-256 |
| --- | --- | --- |
| `data/raw/KDDTrain+.txt` | [Full train set](https://raw.githubusercontent.com/defcom17/NSL_KDD/27bbbdf5c5cccf9970b8b6037a0f19dc09c5a0a9/KDDTrain%2B.txt) | `1b86d2f957b33082081bba410fe129b475efebcc13c9014c3f447c8271aadf95` |
| `data/raw/KDDTest+.txt` | [Full test set](https://raw.githubusercontent.com/defcom17/NSL_KDD/27bbbdf5c5cccf9970b8b6037a0f19dc09c5a0a9/KDDTest%2B.txt) | `fa46b0935342616aa83b7c2578db355b6a7aaabbc492248172c7a1e8b7ab8f84` |

Citation required by the publisher. M. Tavallaee, E. Bagheri, W. Lu, and A. A. Ghorbani, *A Detailed Analysis of the KDD CUP 99 Data Set*, CISDA, 2009. [Paper](https://ieeexplore.ieee.org/document/5356528)

The five-class mapping in `ml/data.py` follows the commonly reported KDDTest+ class counts. In particular, it places `httptunnel` in U2R. [Published mapping and counts](https://www.mdpi.com/2073-8994/12/9/1458)
