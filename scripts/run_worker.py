
from predictops.core.logging import setup_logging
from predictops.workers.event_processor import SensorEventProcessor


def main() -> None:
    setup_logging()

    processor = SensorEventProcessor()

    try:
        processor.run_forever()
    except KeyboardInterrupt:
        print("\nWorker shutdown requested.")
    finally:
        processor.close()


if __name__ == "__main__":
    main()
