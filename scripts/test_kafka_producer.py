
from predictops.core.logging import setup_logging
from predictops.messaging.kafka_producer import SensorEventProducer
from predictops.schemas.events import SensorReadingEvent
from predictops.schemas.sensor import SensorReading


def main() -> None:
    setup_logging()

    event = SensorReadingEvent(
        machine_id="MACHINE-L-001",
        sensor_reading=SensorReading(
            air_temperature=298.1,
            process_temperature=308.6,
            rotational_speed=1500,
            torque=42,
            tool_wear=120,
            machine_type="L",
        ),
    )

    producer = SensorEventProducer()

    try:
        producer.publish(event)
    finally:
        producer.close()


if __name__ == "__main__":
    main()
