from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, func, select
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


@router.get("/history")
def prediction_history(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> dict:
    records = db.scalars(
        select(SensorReadingRecord)
        .order_by(desc(SensorReadingRecord.created_at))
        .offset(offset)
        .limit(limit)
    ).all()

    total = db.scalar(
        select(func.count()).select_from(SensorReadingRecord)
    )

    return {
        "total": total or 0,
        "limit": limit,
        "offset": offset,
        "items": [
            {
                "id": record.id,
                "air_temperature": record.air_temperature,
                "process_temperature": record.process_temperature,
                "rotational_speed": record.rotational_speed,
                "torque": record.torque,
                "tool_wear": record.tool_wear,
                "machine_type": record.machine_type,
                "failure_prediction": record.failure_prediction,
                "failure_probability": record.failure_probability,
                "created_at": record.created_at,
            }
            for record in records
        ],
    }


@router.get("/stats")
def prediction_stats(
    db: Session = Depends(get_db),
) -> dict:
    total = db.scalar(
        select(func.count()).select_from(SensorReadingRecord)
    ) or 0

    failures = db.scalar(
        select(func.count())
        .select_from(SensorReadingRecord)
        .where(SensorReadingRecord.failure_prediction.is_(True))
    ) or 0

    average_probability = db.scalar(
        select(func.avg(SensorReadingRecord.failure_probability))
    )

    normal = total - failures

    return {
        "total_predictions": total,
        "failures": failures,
        "normal_predictions": normal,
        "failure_rate": failures / total if total else 0.0,
        "average_failure_probability": (
            float(average_probability)
            if average_probability is not None
            else 0.0
        ),
    }
