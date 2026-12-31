
from predictops.core.logging import setup_logging
from predictops.messaging.kafka_consumer import SensorEventConsumer


def main() -> None:
    setup_logging()

    consumer = SensorEventConsumer()

    try:
        message = consumer.consume_one()

        if message is not None:
            print("\nReceived event:")
            print(message.event.model_dump_json(indent=2))

            consumer.commit(message)
        else:
            print("No event received.")

    finally:
        consumer.close()


if __name__ == "__main__":
    main()
