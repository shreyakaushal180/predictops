
from predictops.core.logging import setup_logging
from predictops.messaging.kafka_producer import SensorEventProducer
from predictops.schemas.events import SensorReadingEvent
from predictops.schemas.sensor import SensorReading


def main() -> None:
    setup_logging()

    reading = SensorReading(
        air_temperature=298.1,
        process_temperature=308.6,
        rotational_speed=1500.0,
        torque=42.0,
        tool_wear=120.0,
        machine_type="L",
    )

    # Create ONE event with ONE UUID.
    event = SensorReadingEvent(
        machine_id="MACHINE-L-002",
        sensor_reading=reading,
    )

    producer = SensorEventProducer()

    try:
        print(f"Publishing event ID: {event.event_id}")

        producer.publish(event)
        producer.publish(event)

        print("Published the same event twice.")

    finally:
        producer.close()


if __name__ == "__main__":
    main()
