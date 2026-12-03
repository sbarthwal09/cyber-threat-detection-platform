"""One shared schema for training, uploaded records, and held-out replay."""

from pathlib import Path

import numpy as np
import pandas as pd

FEATURES = [
    "duration", "protocol_type", "service", "flag", "src_bytes", "dst_bytes", "land",
    "wrong_fragment", "urgent", "hot", "num_failed_logins", "logged_in",
    "num_compromised", "root_shell", "su_attempted", "num_root", "num_file_creations",
    "num_shells", "num_access_files", "num_outbound_cmds", "is_host_login",
    "is_guest_login", "count", "srv_count", "serror_rate", "srv_serror_rate",
    "rerror_rate", "srv_rerror_rate", "same_srv_rate", "diff_srv_rate",
    "srv_diff_host_rate", "dst_host_count", "dst_host_srv_count", "dst_host_same_srv_rate",
    "dst_host_diff_srv_rate", "dst_host_same_src_port_rate", "dst_host_srv_diff_host_rate",
    "dst_host_serror_rate", "dst_host_srv_serror_rate", "dst_host_rerror_rate",
    "dst_host_srv_rerror_rate",
]
CATEGORICAL = ["protocol_type", "service", "flag"]
NUMERIC = [column for column in FEATURES if column not in CATEGORICAL]
METADATA = ["label", "difficulty"]
CATEGORIES = ["Normal", "DoS", "Probe", "R2L", "U2R"]
BINARY_CLASSES = ["Normal", "Attack"]
ATTACK_GROUPS = {
    "DoS": "apache2 back land mailbomb neptune pod processtable smurf teardrop udpstorm",
    "Probe": "ipsweep mscan nmap portsweep saint satan",
    "R2L": (
        "ftp_write guess_passwd imap multihop named phf sendmail snmpgetattack "
        "snmpguess spy warezclient warezmaster worm xlock xsnoop"
    ),
    "U2R": "buffer_overflow httptunnel loadmodule perl ps rootkit sqlattack xterm",
}
LABEL_MAP = {"normal": "Normal"}
for category, labels in ATTACK_GROUPS.items():
    LABEL_MAP.update({label: category for label in labels.split()})


def clean_features(frame: pd.DataFrame) -> pd.DataFrame:
    """Reject incomplete records and normalize types before the fitted transformer."""
    missing = set(FEATURES) - set(frame.columns)
    if missing:
        raise ValueError(f"Missing columns: {', '.join(sorted(missing))}")
    if frame.empty:
        raise ValueError("Provide at least one connection record.")
    cleaned = frame[FEATURES].copy()
    for column in CATEGORICAL:
        values = cleaned[column].astype("string").str.strip()
        if values.isna().any() or values.eq("").any():
            raise ValueError(f"Column {column} requires a value in every row.")
        # Flags conventionally use uppercase names such as SF. Services use lowercase.
        cleaned[column] = values.str.upper() if column == "flag" else values.str.lower()
    for column in NUMERIC:
        values = pd.to_numeric(cleaned[column], errors="coerce").astype(float)
        if not np.isfinite(values).all() or values.lt(0).any():
            raise ValueError(f"Column {column} requires finite, nonnegative numbers.")
        # Rates are fractions. Bound other fields to keep numeric conversions safe.
        upper = 1 if column.endswith("_rate") else 2**53 - 1
        if values.gt(upper).any():
            raise ValueError(f"Column {column} requires values no greater than {upper}.")
        cleaned[column] = values
    return cleaned


def load_nsl_kdd(path: Path) -> tuple[pd.DataFrame, pd.Series]:
    """Read official headerless text and map original labels into five classes."""
    if not path.is_file():
        raise FileNotFoundError(f"{path} is missing. Run python -m ml.download.")
    frame = pd.read_csv(path, header=None, dtype=str, keep_default_na=False)
    if frame.shape[1] != len(FEATURES) + len(METADATA):
        raise ValueError(f"{path.name} must contain 43 columns.")
    frame.columns = FEATURES + METADATA
    original = frame["label"].str.strip().str.lower().str.rstrip(".")
    categories = original.map(LABEL_MAP)
    if categories.isna().any():
        unknown = sorted(original[categories.isna()].unique())
        raise ValueError(f"Unrecognized NSL-KDD labels: {', '.join(unknown)}")
    return clean_features(frame), categories.rename("category")
