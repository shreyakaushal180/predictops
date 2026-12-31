
import pandas as pd

from ml.inference.predict import predict_failure
from predictops.schemas.sensor import SensorReading


def main() -> None:
    df = pd.read_csv("ml/data/ai4i2020.csv")
    failures = df[df["Machine failure"] == 1].head(15)

    for _, row in failures.iterrows():
        reading = SensorReading(
            air_temperature=row["Air temperature [K]"],
            process_temperature=row["Process temperature [K]"],
            rotational_speed=row["Rotational speed [rpm]"],
            torque=row["Torque [Nm]"],
            tool_wear=row["Tool wear [min]"],
            machine_type=row["Type"],
        )

        result = predict_failure(reading)

        print(
            f"Type={row['Type']} | "
            f"Actual failure=1 | "
            f"Predicted={int(result['failure_detected'])} | "
            f"Probability={result['failure_probability']:.4f}"
        )


if __name__ == "__main__":
    main()
