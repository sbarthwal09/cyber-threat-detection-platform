"""Small synthetic fixtures exercise parsing only and never contribute metrics."""

import numpy as np
import pandas as pd
import pytest
from scipy.sparse import issparse

from ml.data import FEATURES, clean_features, load_nsl_kdd
from ml.preprocess import make_preprocessor


def record() -> dict:
    """Create one synthetic row with all 41 fields."""
    return dict.fromkeys(FEATURES, 0) | {
        "protocol_type": " TCP ", "service": "http", "flag": " sf ",
    }


def test_normalizes_types_and_accepts_unseen_category():
    train = clean_features(pd.DataFrame([record()]))
    incoming = clean_features(pd.DataFrame([record() | {"service": "unknown_demo_service"}]))
    transformer = make_preprocessor().fit(train)
    encoded = transformer.transform(incoming)
    assert train.iloc[0]["protocol_type"] == "tcp"
    assert train.iloc[0]["flag"] == "SF"
    assert encoded.shape[1] == transformer.transform(train).shape[1]
    assert np.isfinite(encoded.data if issparse(encoded) else encoded).all()


@pytest.mark.parametrize("bad", ["", "inf", "-1", "letters", "1e200"])
def test_rejects_bad_numeric_values(bad):
    with pytest.raises(ValueError, match="src_bytes"):
        clean_features(pd.DataFrame([record() | {"src_bytes": bad}]))


def test_rejects_rate_above_one():
    with pytest.raises(ValueError, match="same_srv_rate"):
        clean_features(pd.DataFrame([record() | {"same_srv_rate": 1.2}]))


@pytest.mark.parametrize("original", ["buffer_overflow", "httptunnel"])
def test_mapping_excludes_label_and_difficulty(tmp_path, original):
    path = tmp_path / "mini.txt"
    path.write_text(",".join(map(str, record().values())) + f",{original},15\n")
    features, labels = load_nsl_kdd(path)
    assert list(features.columns) == FEATURES
    assert labels.tolist() == ["U2R"]
