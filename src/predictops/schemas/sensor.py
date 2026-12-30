
from typing import Literal

from pydantic import BaseModel, Field


class SensorReading(BaseModel):
    air_temperature: float = Field(
        gt=0, alias="Air temperature [K]"
    )
    process_temperature: float = Field(
        gt=0, alias="Process temperature [K]"
    )
    rotational_speed: float = Field(
        gt=0, alias="Rotational speed [rpm]"
    )
    torque: float = Field(
        ge=0, alias="Torque [Nm]"
    )
    tool_wear: float = Field(
        ge=0, alias="Tool wear [min]"
    )
    machine_type: Literal["L", "M", "H"] = Field(alias="Type")

    model_config = {
        "populate_by_name": True,
    }
