
from fastapi import APIRouter, HTTPException

from ml.inference.predict import predict_failure
from predictops.core.logging import get_logger
from predictops.schemas.sensor import SensorReading

router = APIRouter(prefix="/predictions", tags=["Predictions"])
logger = get_logger(__name__)


@router.post("/failure")
def predict_machine_failure(sensor: SensorReading) -> dict:
    try:
        result = predict_failure(sensor)
        logger.info("Machine failure prediction completed")
        return result
    except Exception:
        logger.exception("Machine failure prediction failed")
        raise HTTPException(
            status_code=500,
            detail="Prediction service encountered an error.",
        )
