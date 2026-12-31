import time

from prometheus_client import start_http_server
from sqlalchemy import select

from ml.inference.predict import predict_failure
from predictops.cache.event_store import RedisEventStore
from predictops.core.logging import get_logger
from predictops.core.metrics import (
    EVENT_PROCESSING_DURATION,
    EVENTS_PROCESSED_TOTAL,
    FAILURE_PROBABILITY,
    KAFKA_CONSUMER_RUNNING,
    PREDICTIONS_TOTAL,
)
from predictops.db.models import SensorReadingRecord
from predictops.db.session import get_session_factory
from predictops.messaging.kafka_consumer import (
    ConsumedSensorEvent,
    SensorEventConsumer,
)

logger = get_logger(__name__)


class SensorEventProcessor:
    def __init__(self) -> None:
        self.consumer = SensorEventConsumer()
        self.event_store = RedisEventStore()
        self.session_factory = get_session_factory()

    def process(self, message: ConsumedSensorEvent) -> None:
        start_time = time.perf_counter()

        try:
            self._process_event(message)
        except Exception:
            EVENTS_PROCESSED_TOTAL.labels(status="failed").inc()
            raise
        else:
            EVENTS_PROCESSED_TOTAL.labels(status="success").inc()
        finally:
            EVENT_PROCESSING_DURATION.observe(
                time.perf_counter() - start_time
            )

    def _process_event(self, message: ConsumedSensorEvent) -> None:
        event = message.event
        event_id = event.event_id

        logger.info(
            "Processing sensor event | event_id=%s | machine_id=%s",
            event_id,
            event.machine_id,
        )

        # Fast duplicate check using Redis.
        if self.event_store.is_processed(event_id):
            logger.info("Event already processed in Redis: %s", event_id)
            self.consumer.commit(message)
            return

        # PostgreSQL is the durable source of truth.
        with self.session_factory() as session:
            existing_record = session.scalar(
                select(SensorReadingRecord).where(
                    SensorReadingRecord.event_id == event_id
                )
            )

            if existing_record is None:
                result = predict_failure(event.sensor_reading)

                record = SensorReadingRecord(
                    event_id=event_id,
                    air_temperature=event.sensor_reading.air_temperature,
                    process_temperature=event.sensor_reading.process_temperature,
                    rotational_speed=event.sensor_reading.rotational_speed,
                    torque=event.sensor_reading.torque,
                    tool_wear=event.sensor_reading.tool_wear,
                    machine_type=event.sensor_reading.machine_type,
                    failure_prediction=result["failure_detected"],
                    failure_probability=result["failure_probability"],
                )

                session.add(record)
                session.commit()

                prediction_label = (
                    "failure" if result["failure_detected"] else "normal"
                )

                PREDICTIONS_TOTAL.labels(
                    prediction=prediction_label
                ).inc()

                FAILURE_PROBABILITY.observe(
                    result["failure_probability"]
                )

                logger.info(
                    "Prediction persisted | event_id=%s | record_id=%s "
                    "| failure=%s | probability=%.4f",
                    event_id,
                    record.id,
                    result["failure_detected"],
                    result["failure_probability"],
                )

            else:
                logger.info(
                    "Event already exists in PostgreSQL | event_id=%s",
                    event_id,
                )

        # Redis operations happen after the database transaction.
        # If Redis fails, Kafka remains uncommitted and the event is retried.
        self.event_store.update_latest_reading(event)
        self.event_store.mark_processed(event_id)

        # Acknowledge only after successful persistence and Redis updates.
        self.consumer.commit(message)

        logger.info(
            "Sensor event processing completed | event_id=%s",
            event_id,
        )

    def run_forever(self) -> None:
        logger.info("Sensor event processor started")

        start_http_server(8001, addr="0.0.0.0")
        KAFKA_CONSUMER_RUNNING.set(1)

        try:
            while True:
                message = self.consumer.consume_one(timeout_ms=10000)

                if message is None:
                    continue

                # Let failures terminate the worker.
                # An uncommitted event can then be redelivered on restart.
                self.process(message)
        finally:
            KAFKA_CONSUMER_RUNNING.set(0)

    def close(self) -> None:
        self.consumer.close()
        self.event_store.client.close()
        KAFKA_CONSUMER_RUNNING.set(0)
        logger.info("Sensor event processor stopped")

