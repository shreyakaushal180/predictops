
import os
from functools import lru_cache

import mlflow
import mlflow.sklearn
import pandas as pd

from predictops.schemas.sensor import SensorReading

mlflow.set_tracking_uri(
    os.getenv("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db")
)

MODEL_URI = "models:/predictops-failure-classifier/1"

FEATURE_COLUMNS = [
    "Air temperature [K]",
    "Process temperature [K]",
    "Rotational speed [rpm]",
    "Torque [Nm]",
    "Tool wear [min]",
    "Type",
]


@lru_cache(maxsize=1)
def load_model():
    """Load and cache the registered sklearn model."""
    return mlflow.sklearn.load_model(MODEL_URI)


def predict_failure(sensor_reading: SensorReading) -> dict:
    """Predict machine failure from validated sensor readings."""
    sample = pd.DataFrame(
        [sensor_reading.model_dump(by_alias=True)]
    )[FEATURE_COLUMNS]

    model = load_model()

    prediction = int(model.predict(sample)[0])
    probability = float(model.predict_proba(sample)[0][1])

    return {
        "failure_prediction": prediction,
        "failure_detected": prediction == 1,
        "failure_probability": round(probability, 4),
    }
