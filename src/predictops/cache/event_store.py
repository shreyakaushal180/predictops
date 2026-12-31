
import json
from uuid import UUID

from predictops.cache.redis_client import get_redis_client
from predictops.schemas.events import SensorReadingEvent


PROCESSED_EVENT_TTL = 86400
LATEST_READING_TTL = 3600


class RedisEventStore:
    def __init__(self) -> None:
        self.client = get_redis_client()

    def is_processed(self, event_id: UUID) -> bool:
        key = f"predictops:processed:{event_id}"
        return bool(self.client.exists(key))

    def mark_processed(self, event_id: UUID) -> None:
        key = f"predictops:processed:{event_id}"

        self.client.set(
            key,
            "1",
            ex=PROCESSED_EVENT_TTL,
        )

    def update_latest_reading(
        self,
        event: SensorReadingEvent,
    ) -> None:
        key = f"predictops:machine:{event.machine_id}:latest"

        self.client.set(
            key,
            event.model_dump_json(),
            ex=LATEST_READING_TTL,
        )

    def get_latest_reading(self, machine_id: str) -> dict | None:
        key = f"predictops:machine:{machine_id}:latest"
        value = self.client.get(key)

        if value is None:
            return None

        return json.loads(value)
