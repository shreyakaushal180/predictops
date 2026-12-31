
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ml.inference.predict import predict_failure
from predictops.core.logging import get_logger
from predictops.core.metrics import (
    FAILURE_PROBABILITY,
    PREDICTIONS_TOTAL,
)
from predictops.db.models import SensorReadingRecord
from predictops.db.session import get_session_factory
from predictops.schemas.sensor import SensorReading

router = APIRouter(prefix="/predictions", tags=["Predictions"])
logger = get_logger(__name__)


def get_db():
    session_factory = get_session_factory()

    with session_factory() as session:
        yield session


@router.post("/failure")
def predict_machine_failure(
    sensor: SensorReading,
    db: Session = Depends(get_db),
) -> dict:
    try:
        result = predict_failure(sensor)

        record = SensorReadingRecord(
            air_temperature=sensor.air_temperature,
            process_temperature=sensor.process_temperature,
            rotational_speed=sensor.rotational_speed,
            torque=sensor.torque,
            tool_wear=sensor.tool_wear,
            machine_type=sensor.machine_type,
            failure_prediction=result["failure_detected"],
            failure_probability=result["failure_probability"],
        )

        db.add(record)
        db.commit()
        db.refresh(record)

        prediction_label = (
            "failure" if result["failure_detected"] else "normal"
        )

        PREDICTIONS_TOTAL.labels(
            prediction=prediction_label
        ).inc()

        FAILURE_PROBABILITY.observe(
            result["failure_probability"]
        )

        logger.info(
            "Prediction completed and saved. Record ID: %s",
            record.id,
        )

        return result

    except Exception:
        db.rollback()
        logger.exception("Prediction or database persistence failed")
        raise HTTPException(
            status_code=500,
            detail="Prediction service encountered an error.",
        )
