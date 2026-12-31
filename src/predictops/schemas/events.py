
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from predictops.schemas.sensor import SensorReading


class SensorReadingEvent(BaseModel):
    event_id: UUID = Field(default_factory=uuid4)
    event_version: Literal["1.0"] = "1.0"
    machine_id: str = Field(min_length=1, max_length=64)
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    sensor_reading: SensorReading
