
import random
import time

import pandas as pd

from predictops.core.logging import get_logger
from predictops.messaging.kafka_producer import SensorEventProducer
from predictops.schemas.events import SensorReadingEvent
from predictops.schemas.sensor import SensorReading

logger = get_logger(__name__)

FAILURE_EXAMPLES_PATH = "ml/data/ai4i2020.csv"


class MachineSimulator:
    def __init__(
        self,
        machine_id: str,
        machine_type: str,
        scenario: str = "normal",
    ) -> None:
        if scenario not in {"normal", "degrading", "critical"}:
            raise ValueError(f"Unsupported scenario: {scenario}")

        self.machine_id = machine_id
        self.machine_type = machine_type
        self.scenario = scenario

        self.air_temperature = random.uniform(298.0, 300.0)
        self.process_temperature = random.uniform(308.0, 310.0)
        self.rotational_speed = random.uniform(1400.0, 1800.0)
        self.torque = random.uniform(30.0, 40.0)
        self.tool_wear = random.uniform(50.0, 100.0)

        self.failure_templates = self._load_failure_templates()

        if not self.failure_templates:
            raise ValueError(
                f"No failure examples found for machine type {machine_type}"
            )

        self.target = random.choice(self.failure_templates)

    def _load_failure_templates(self) -> list[dict[str, float]]:
        df = pd.read_csv(FAILURE_EXAMPLES_PATH)

        failures = df[
            (df["Machine failure"] == 1)
            & (df["Type"] == self.machine_type)
        ]

        columns = [
            "Air temperature [K]",
            "Process temperature [K]",
            "Rotational speed [rpm]",
            "Torque [Nm]",
            "Tool wear [min]",
        ]

        return failures[columns].to_dict(orient="records")

    def _generate_normal_reading(self) -> SensorReading:
        self.air_temperature += random.uniform(-0.05, 0.05)
        self.process_temperature += random.uniform(-0.05, 0.05)
        self.rotational_speed += random.uniform(-5.0, 5.0)
        self.torque += random.uniform(-0.2, 0.2)
        self.tool_wear += random.uniform(0.1, 1.0)

        return self._build_reading(
            self.air_temperature,
            self.process_temperature,
            self.rotational_speed,
            self.torque,
            self.tool_wear,
        )

    def _generate_degrading_reading(self) -> SensorReading:
        # Gradually move the operating state towards a real failure example.
        self.air_temperature += (
            self.target["Air temperature [K]"] - self.air_temperature
        ) * 0.03

        self.process_temperature += (
            self.target["Process temperature [K]"]
            - self.process_temperature
        ) * 0.03

        self.rotational_speed += (
            self.target["Rotational speed [rpm]"]
            - self.rotational_speed
        ) * 0.03

        self.torque += (
            self.target["Torque [Nm]"] - self.torque
        ) * 0.03

        self.tool_wear += (
            self.target["Tool wear [min]"] - self.tool_wear
        ) * 0.03

        return self._build_reading(
            self.air_temperature,
            self.process_temperature,
            self.rotational_speed,
            self.torque,
            self.tool_wear,
        )

    def _generate_critical_reading(self) -> SensorReading:
        # Generate a slightly varied reading around a real failure example.
        return self._build_reading(
            self.target["Air temperature [K]"] + random.uniform(-0.1, 0.1),
            self.target["Process temperature [K]"]
            + random.uniform(-0.1, 0.1),
            self.target["Rotational speed [rpm]"]
            + random.uniform(-5, 5),
            self.target["Torque [Nm]"] + random.uniform(-0.5, 0.5),
            self.target["Tool wear [min]"] + random.uniform(-2, 2),
        )

    def _build_reading(
        self,
        air_temperature: float,
        process_temperature: float,
        rotational_speed: float,
        torque: float,
        tool_wear: float,
    ) -> SensorReading:
        return SensorReading(
            air_temperature=round(air_temperature, 2),
            process_temperature=round(process_temperature, 2),
            rotational_speed=round(rotational_speed, 2),
            torque=round(torque, 2),
            tool_wear=round(tool_wear, 2),
            machine_type=self.machine_type,
        )

    def generate_reading(self) -> SensorReading:
        if self.scenario == "normal":
            return self._generate_normal_reading()

        if self.scenario == "degrading":
            return self._generate_degrading_reading()

        return self._generate_critical_reading()

    def generate_event(self) -> SensorReadingEvent:
        return SensorReadingEvent(
            machine_id=self.machine_id,
            sensor_reading=self.generate_reading(),
        )


class SensorSimulator:
    def __init__(self, interval_seconds: float = 2.0) -> None:
        self.interval_seconds = interval_seconds

        self.machines = [
            MachineSimulator("MACHINE-L-001", "L", "normal"),
            MachineSimulator("MACHINE-M-001", "M", "degrading"),
            MachineSimulator("MACHINE-H-001", "H", "critical"),
        ]

        self.producer = SensorEventProducer()

    def run_forever(self) -> None:
        logger.info(
            "Sensor simulator started | machines=%s | interval=%.1fs",
            len(self.machines),
            self.interval_seconds,
        )

        try:
            while True:
                for machine in self.machines:
                    event = machine.generate_event()
                    self.producer.publish(event)

                    logger.info(
                        "Simulated reading | machine=%s | scenario=%s",
                        machine.machine_id,
                        machine.scenario,
                    )

                time.sleep(self.interval_seconds)

        except KeyboardInterrupt:
            logger.info("Sensor simulator shutdown requested")

        finally:
            self.producer.close()
            logger.info("Sensor simulator stopped")
