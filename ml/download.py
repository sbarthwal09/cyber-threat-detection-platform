"""Download the two checksum-verified NSL-KDD files from a pinned mirror."""

import hashlib
from pathlib import Path
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import urlopen

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
MIRROR = "https://raw.githubusercontent.com/defcom17/NSL_KDD/27bbbdf5c5cccf9970b8b6037a0f19dc09c5a0a9"
FILES = {
    "KDDTrain+.txt": "1b86d2f957b33082081bba410fe129b475efebcc13c9014c3f447c8271aadf95",
    "KDDTest+.txt": "fa46b0935342616aa83b7c2578db355b6a7aaabbc492248172c7a1e8b7ab8f84",
}


def download() -> None:
    """Verify files before replacing anything the training command might read."""
    RAW.mkdir(parents=True, exist_ok=True)
    for name, expected in FILES.items():
        target = RAW / name
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() == expected:
            print(f"Verified {target.name}")
            continue
        with urlopen(f"{MIRROR}/{quote(name, safe='')}", timeout=60) as response:
            payload = response.read()
        if hashlib.sha256(payload).hexdigest() != expected:
            raise ValueError(f"Checksum mismatch for {name}")
        temporary = target.with_suffix(".tmp")
        temporary.write_bytes(payload)
        temporary.replace(target)
        print(f"Downloaded {target.name}")


if __name__ == "__main__":
    try:
        download()
    except (OSError, URLError, ValueError) as error:
        raise SystemExit(f"{error}. See data/README.md for manual download paths.") from error
