
from predictops.core.logging import setup_logging
from predictops.simulation.sensor_simulator import SensorSimulator


def main() -> None:
    setup_logging()

    simulator = SensorSimulator(interval_seconds=2.0)
    simulator.run_forever()


if __name__ == "__main__":
    main()
