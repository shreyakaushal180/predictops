
from uuid import uuid4

from predictops.cache.event_store import RedisEventStore
from predictops.schemas.events import SensorReadingEvent
from predictops.schemas.sensor import SensorReading


def main() -> None:
    store = RedisEventStore()

    event = SensorReadingEvent(
        machine_id="MACHINE-L-001",
        sensor_reading=SensorReading(
            **{
                "Air temperature [K]": 298.1,
                "Process temperature [K]": 308.6,
                "Rotational speed [rpm]": 1551,
                "Torque [Nm]": 42.8,
                "Tool wear [min]": 0,
                "Type": "L",
            }
        ),
    )

    test_event_id = uuid4()

    try:
        print(
            "Initially processed:",
            store.is_processed(test_event_id),
        )

        store.mark_processed(test_event_id)

        print(
            "After marking processed:",
            store.is_processed(test_event_id),
        )

        store.update_latest_reading(event)

        latest = store.get_latest_reading(event.machine_id)

        print("Latest machine ID:", latest["machine_id"])
        print("Latest event ID:", latest["event_id"])
        print("Latest sensor reading:", latest["sensor_reading"])

    finally:
        store.client.delete(f"predictops:processed:{test_event_id}")
        store.client.delete(
            f"predictops:machine:{event.machine_id}:latest"
        )


if __name__ == "__main__":
    main()
