
from sqlalchemy import select

from predictops.db.models import SensorReadingRecord
from predictops.db.session import get_session_factory


def test_database_insert_and_read() -> None:
    SessionLocal = get_session_factory()

    with SessionLocal() as session:
        record = SensorReadingRecord(
            air_temperature=300.0,
            process_temperature=310.0,
            rotational_speed=1500.0,
            torque=40.0,
            tool_wear=100.0,
            machine_type="L",
            failure_prediction=False,
            failure_probability=0.12,
        )

        session.add(record)
        session.commit()
        session.refresh(record)

        print("Inserted record ID:", record.id)

        saved_record = session.scalar(
            select(SensorReadingRecord).where(
                SensorReadingRecord.id == record.id
            )
        )

        print("Retrieved machine type:", saved_record.machine_type)
        print("Retrieved prediction:", saved_record.failure_prediction)
        print("Retrieved probability:", saved_record.failure_probability)


if __name__ == "__main__":
    test_database_insert_and_read()
