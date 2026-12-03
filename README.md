# Cyber Threat Detection Platform

Network intrusion detection minor project for CSE4-G11, Uttaranchal University. The app classifies previously collected connection records and displays alerts.

Use Python 3.11. Create and activate a virtual environment, install `requirements.txt`, and run `python -m ml.download` to obtain NSL-KDD. The exact download paths and checksums are in [data/README.md](data/README.md).

Run `python -m pytest` and `python -m uvicorn backend.main:app --port 3000` from the repository root.
