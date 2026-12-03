"""Combine the two selected classifiers in the same way for evaluation and serving."""

import numpy as np
import pandas as pd

from ml.data import BINARY_CLASSES, CATEGORIES


def predict_connections(models: dict, features: pd.DataFrame) -> pd.DataFrame:
    """Use binary classification to gate alerts, then choose the leading attack category."""
    binary_scores = models["binary"].predict_proba(features)
    binary_choice = binary_scores.argmax(axis=1)
    row_indices = np.arange(len(features))

    # Once the gate says Attack, restrict the category choice to attack classes.
    # Keep the raw category probability so this restriction cannot inflate the score.
    category_scores = models["multiclass"].predict_proba(features)
    category_choice = np.where(binary_choice == 1, category_scores[:, 1:].argmax(axis=1) + 1, 0)
    return pd.DataFrame(
        {
            "prediction": np.asarray(BINARY_CLASSES)[binary_choice],
            "category": np.asarray(CATEGORIES)[category_choice],
            "confidence": binary_scores[row_indices, binary_choice],
            "attack_score": binary_scores[:, 1],
            "category_score": category_scores[row_indices, category_choice],
        }
    )
