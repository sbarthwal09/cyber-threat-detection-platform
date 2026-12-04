"""Opt-in runtime download of the same official test split used by training."""

import hashlib
import logging
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

from ml.download import FILES, MIRROR

LOGGER = logging.getLogger(__name__)
TEST_NAME = "KDDTest+.txt"
MAX_TEST_BYTES = 8 * 1024 * 1024


def prepare_replay_file(target: Path, download_missing: bool) -> None:
    """Keep mounted data as-is. Verify a fetched test split before storing it."""
    if target.is_file() or not download_missing:
        return
    with urlopen(f"{MIRROR}/{quote(TEST_NAME, safe='')}", timeout=15) as response:
        payload = response.read(MAX_TEST_BYTES + 1)
    if len(payload) > MAX_TEST_BYTES or hashlib.sha256(payload).hexdigest() != FILES[TEST_NAME]:
        raise ValueError("The downloaded test file failed its size or checksum check.")
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_suffix(".download")
    temporary.write_bytes(payload)
    temporary.replace(target)
    LOGGER.info("Downloaded and verified the NSL-KDD test file.")
