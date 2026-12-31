from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field


class SensorReading(BaseModel):
    air_temperature: Annotated[
        float, Field(gt=0, alias="Air temperature [K]")
    ]

    process_temperature: Annotated[
        float, Field(gt=0, alias="Process temperature [K]")
    ]

    rotational_speed: Annotated[
        float, Field(gt=0, alias="Rotational speed [rpm]")
    ]

    torque: Annotated[
        float, Field(ge=0, alias="Torque [Nm]")
    ]

    tool_wear: Annotated[
        float, Field(ge=0, alias="Tool wear [min]")
    ]

    machine_type: Annotated[
        Literal["L", "M", "H"], Field(alias="Type")
    ]

    model_config = ConfigDict(
        populate_by_name=True,
        validate_by_name=True,
        validate_by_alias=True,
    )