"""Capture the actual probabilities used by the unchanged inference function."""

from ml.data import BINARY_CLASSES, CATEGORIES
from ml.predict import predict_connections


class ScoreCapture:
    def __init__(self, pipeline):
        self.pipeline = pipeline
        self.scores = None

    def predict_proba(self, features):
        # Keep this local to one request so simultaneous predictions cannot mix scores.
        self.scores = self.pipeline.predict_proba(features)
        return self.scores


def score_with_details(models, features):
    """Return the existing decisions plus detail snapshots for predicted attacks."""
    captured = {task: ScoreCapture(model) for task, model in models.items()}
    decisions = predict_connections(captured, features).to_dict(orient="records")
    details = {}
    for index, decision in enumerate(decisions):
        if decision["prediction"] == "Attack":
            details[index] = {
                "record": features.iloc[index].to_dict(),
                "probabilities": {
                    task: dict(zip(classes, map(float, captured[task].scores[index])))
                    for task, classes in [("binary", BINARY_CLASSES), ("multiclass", CATEGORIES)]
                },
            }
    return decisions, details
