from datetime import timedelta

import pandas as pd
import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import dag, task

DATA_PATH = "/opt/airflow/project/ml/data/ai4i2020.csv"

REQUIRED_COLUMNS = [
    "Air temperature [K]",
    "Process temperature [K]",
    "Rotational speed [rpm]",
    "Torque [Nm]",
    "Tool wear [min]",
    "Type",
    "Machine failure",
]


@dag(
    dag_id="predictops_ml_training",
    description=(
        "Validate factory data, train models, evaluate "
        "and register eligible candidates"
    ),
    schedule="@weekly",
    start_date=pendulum.datetime(2027, 1, 1, tz="UTC"),
    catchup=False,
    default_args={
        "owner": "predictops",
        "retries": 1,
        "retry_delay": timedelta(minutes=5),
    },
    tags=["predictops", "mlops", "training"],
)
def predictops_ml_training():

    @task
    def validate_dataset():
        df = pd.read_csv(DATA_PATH)

        missing_columns = [
            column
            for column in REQUIRED_COLUMNS
            if column not in df.columns
        ]

        if missing_columns:
            raise ValueError(
                f"Missing required columns: {missing_columns}"
            )

        if len(df) < 1000:
            raise ValueError(
                f"Dataset too small: {len(df)} rows"
            )

        if df[REQUIRED_COLUMNS].isnull().any().any():
            raise ValueError(
                "Dataset contains missing values"
            )

        target_values = set(
            df["Machine failure"].unique()
        )

        if target_values != {0, 1}:
            raise ValueError(
                f"Unexpected target classes: {target_values}"
            )

        print(f"Dataset validation passed: {len(df)} rows")
        print("Target distribution:")
        print(df["Machine failure"].value_counts().to_dict())

    train_model = BashOperator(
        task_id="train_and_evaluate_models",
        bash_command=(
            "python /opt/airflow/project/"
            "ml/training/train_baseline.py"
        ),
        execution_timeout=timedelta(hours=2),
    )

    validate_dataset() >> train_model


predictops_ml_training()
