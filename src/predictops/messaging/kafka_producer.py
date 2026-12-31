
import json

from kafka import KafkaProducer
from kafka.errors import KafkaError

from predictops.core.config import get_settings
from predictops.core.logging import get_logger
from predictops.schemas.events import SensorReadingEvent

logger = get_logger(__name__)


class SensorEventProducer:
    def __init__(self) -> None:
        settings = get_settings()

        self.topic = settings.kafka_sensor_topic

        self.producer = KafkaProducer(
            bootstrap_servers=settings.kafka_bootstrap_servers.split(","),
            key_serializer=lambda key: key.encode("utf-8"),
            value_serializer=lambda value: json.dumps(value).encode("utf-8"),
            acks="all",
            retries=5,
            linger_ms=10,
        )

        logger.info("Kafka producer initialized")

    def publish(self, event: SensorReadingEvent) -> None:
        try:
            future = self.producer.send(
                self.topic,
                key=event.machine_id,
                value=event.model_dump(mode="json"),
            )

            metadata = future.get(timeout=10)

            logger.info(
                "Sensor event published | event_id=%s | machine_id=%s "
                "| partition=%s | offset=%s",
                event.event_id,
                event.machine_id,
                metadata.partition,
                metadata.offset,
            )

        except KafkaError:
            logger.exception(
                "Failed to publish sensor event | event_id=%s",
                event.event_id,
            )
            raise

    def close(self) -> None:
        self.producer.flush()
        self.producer.close()
        logger.info("Kafka producer closed")
