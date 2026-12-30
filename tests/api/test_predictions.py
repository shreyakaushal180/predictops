from fastapi.testclient import TestClient
from sqlalchemy import select

from predictops.db.models import SensorReadingRecord
from predictops.db.session import get_session_factory
from predictops.main import app

client = TestClient(app)

VALID_SENSOR_DATA = {
    "Air temperature [K]": 300.0,
    "Process temperature [K]": 310.0,
    "Rotational speed [rpm]": 1500,
    "Torque [Nm]": 40.0,
    "Tool wear [min]": 100,
    "Type": "L",
}


def test_failure_prediction_endpoint():
    response = client.post(
        "/api/v1/predictions/failure",
        json=VALID_SENSOR_DATA,
    )

    assert response.status_code == 200

    result = response.json()

    assert result["failure_prediction"] in [0, 1]
    assert isinstance(result["failure_detected"], bool)
    assert 0 <= result["failure_probability"] <= 1


def test_prediction_rejects_invalid_machine_type():
    invalid_data = VALID_SENSOR_DATA.copy()
    invalid_data["Type"] = "X"

    response = client.post(
        "/api/v1/predictions/failure",
        json=invalid_data,
    )

    assert response.status_code == 422


def test_prediction_rejects_missing_sensor_field():
    invalid_data = VALID_SENSOR_DATA.copy()
    del invalid_data["Torque [Nm]"]

    response = client.post(
        "/api/v1/predictions/failure",
        json=invalid_data,
    )

    assert response.status_code == 422


def test_prediction_is_saved_to_database():
    response = client.post(
        "/api/v1/predictions/failure",
        json=VALID_SENSOR_DATA,
    )

    assert response.status_code == 200

    SessionLocal = get_session_factory()

    with SessionLocal() as session:
        record = session.scalar(
            select(SensorReadingRecord)
            .order_by(SensorReadingRecord.id.desc())
            .limit(1)
        )

        assert record is not None
        assert record.machine_type == "L"
        assert record.air_temperature == 300.0
        assert record.failure_prediction == response.json()[
            "failure_detected"
        ]
        assert record.failure_probability == response.json()[
            "failure_probability"
        ]
