"""Build a fresh preprocessing pipeline for each classifier."""

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.data import CATEGORICAL, NUMERIC


def make_preprocessor(dense: bool = False) -> ColumnTransformer:
    """Learn numeric scales and category columns from training rows only."""
    return ColumnTransformer(
        [
            ("numeric", StandardScaler(), NUMERIC),
            # An unseen test-time category becomes zeros in that field's indicator columns.
            ("categorical", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
        ],
        sparse_threshold=0.0 if dense else 1.0,
    )
