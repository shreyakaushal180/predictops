
import random

from ml.inference.predict import predict_failure
from predictops.simulation.sensor_simulator import MachineSimulator


def main() -> None:
    random.seed(42)

    scenarios = ["normal", "degrading", "critical"]

    for scenario in scenarios:
        machine = MachineSimulator(
            machine_id=f"TEST-{scenario.upper()}",
            machine_type="L",
            scenario=scenario,
        )

        probabilities = []
        failures = 0

        for _ in range(100):
            reading = machine.generate_reading()
            result = predict_failure(reading)

            probability = result["failure_probability"]
            probabilities.append(probability)

            if result["failure_detected"]:
                failures += 1

        average = sum(probabilities) / len(probabilities)

        print(f"\nScenario: {scenario}")
        print(f"Average failure probability: {average:.4f}")
        print(f"Maximum failure probability: {max(probabilities):.4f}")
        print(f"Predicted failures: {failures}/100")


if __name__ == "__main__":
    main()
