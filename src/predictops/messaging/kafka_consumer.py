
import json
from dataclasses import dataclass

from kafka import KafkaConsumer
from kafka.structs import OffsetAndMetadata, TopicPartition
from pydantic import ValidationError

from predictops.core.config import get_settings
from predictops.core.logging import get_logger
from predictops.schemas.events import SensorReadingEvent

logger = get_logger(__name__)


@dataclass
class ConsumedSensorEvent:
    event: SensorReadingEvent
    topic: str
    partition: int
    offset: int


class SensorEventConsumer:
    def __init__(self) -> None:
        settings = get_settings()

        self.consumer = KafkaConsumer(
            settings.kafka_sensor_topic,
            bootstrap_servers=settings.kafka_bootstrap_servers.split(","),
            group_id=settings.kafka_consumer_group,
            auto_offset_reset="earliest",
            enable_auto_commit=False,
            key_deserializer=lambda key: (
                key.decode("utf-8") if key else None
            ),
            value_deserializer=lambda value: json.loads(value.decode("utf-8")),
        )

        logger.info("Kafka consumer initialized")

    def consume_one(
        self,
        timeout_ms: int = 10000,
    ) -> ConsumedSensorEvent | None:
        records = self.consumer.poll(
            timeout_ms=timeout_ms,
            max_records=1,
        )

        for partition_records in records.values():
            for message in partition_records:
                try:
                    event = SensorReadingEvent.model_validate(message.value)

                    logger.info(
                        "Sensor event received and validated | "
                        "event_id=%s | machine_id=%s | partition=%s | offset=%s",
                        event.event_id,
                        event.machine_id,
                        message.partition,
                        message.offset,
                    )

                    return ConsumedSensorEvent(
                        event=event,
                        topic=message.topic,
                        partition=message.partition,
                        offset=message.offset,
                    )

                except ValidationError:
                    logger.exception(
                        "Invalid sensor event received at offset %s",
                        message.offset,
                    )
                    raise

        logger.info("No sensor events available")
        return None

    def commit(self, message: ConsumedSensorEvent) -> None:
        topic_partition = TopicPartition(
            message.topic,
            message.partition,
        )

        self.consumer.commit(
            offsets={
                topic_partition: OffsetAndMetadata(
                    message.offset + 1,
                    "", -1,
                )
            }
        )

        logger.info(
            "Kafka offset committed | topic=%s | partition=%s | offset=%s",
            message.topic,
            message.partition,
            message.offset + 1,
        )

    def close(self) -> None:
        self.consumer.close()
        logger.info("Kafka consumer closed")

