import json
import os
from pathlib import Path

import mlflow
import mlflow.sklearn
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    classification_report,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = PROJECT_ROOT / "ml" / "data" / "ai4i2020.csv"

DEFAULT_TRACKING_URI = (
    f"sqlite:///{(PROJECT_ROOT / 'mlflow.db').as_posix()}"
)

mlflow.set_tracking_uri(
    os.getenv("MLFLOW_TRACKING_URI", DEFAULT_TRACKING_URI)
)

mlflow.set_experiment("predictops-baseline-classification")

TARGET = "Machine failure"

NUMERIC_FEATURES = [
    "Air temperature [K]",
    "Process temperature [K]",
    "Rotational speed [rpm]",
    "Torque [Nm]",
    "Tool wear [min]",
]

CATEGORICAL_FEATURES = ["Type"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

RANDOM_STATE = 42

MIN_TEST_PR_AUC = float(os.getenv("MIN_TEST_PR_AUC", "0.70"))
REGISTERED_MODEL_NAME = "predictops-failure-classifier"



def load_data():
    df = pd.read_csv(DATA_PATH)
    return df[FEATURES], df[TARGET]


def create_preprocessor():
    return ColumnTransformer(
        transformers=[
            (
                "numeric",
                StandardScaler(),
                NUMERIC_FEATURES,
            ),
            (
                "categorical",
                OneHotEncoder(handle_unknown="ignore"),
                CATEGORICAL_FEATURES,
            ),
        ]
    )


def create_models():
    return {
        "logistic_regression": LogisticRegression(
            class_weight="balanced",
            max_iter=2000,
            random_state=RANDOM_STATE,
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=300,
            min_samples_leaf=2,
            class_weight="balanced_subsample",
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),
    }


def evaluate_model(model, X, y):
    predictions = model.predict(X)
    probabilities = model.predict_proba(X)[:, 1]

    return {
        "pr_auc": float(average_precision_score(y, probabilities)),
        "precision": float(
            precision_score(y, predictions, zero_division=0)
        ),
        "recall": float(
            recall_score(y, predictions, zero_division=0)
        ),
        "f1": float(f1_score(y, predictions, zero_division=0)),
    }


def main():
    X, y = load_data()

    X_train, X_temp, y_train, y_temp = train_test_split(
        X,
        y,
        test_size=0.30,
        stratify=y,
        random_state=RANDOM_STATE,
    )

    X_validation, X_test, y_validation, y_test = train_test_split(
        X_temp,
        y_temp,
        test_size=0.50,
        stratify=y_temp,
        random_state=RANDOM_STATE,
    )

    print("Dataset split:")
    print(f"Training:   {len(X_train)}")
    print(f"Validation: {len(X_validation)}")
    print(f"Testing:    {len(X_test)}")

    results = {}
    fitted_models = {}

    for name, classifier in create_models().items():
        pipeline = Pipeline(
            steps=[
                ("preprocessor", create_preprocessor()),
                ("classifier", classifier),
            ]
        )

        with mlflow.start_run(run_name=name) as run:
            pipeline.fit(X_train, y_train)

            metrics = evaluate_model(
                pipeline,
                X_validation,
                y_validation,
            )

            mlflow.log_params({
                "model": name,
                "random_state": RANDOM_STATE,
                "training_rows": len(X_train),
                "validation_rows": len(X_validation),
                "features": ",".join(FEATURES),
            })

            mlflow.log_metrics({
                f"validation_{key}": value
                for key, value in metrics.items()
            })

            results[name] = {
                "metrics": metrics,
                "run_id": run.info.run_id,
            }

            fitted_models[name] = pipeline

            print(f"\n{name}")
            print(json.dumps(metrics, indent=2))
            print("MLflow run ID:", run.info.run_id)

    best_model_name = max(
        results,
        key=lambda name: results[name]["metrics"]["pr_auc"],
    )

    best_model = fitted_models[best_model_name]
    best_run_id = results[best_model_name]["run_id"]

    print("\nSelected model:", best_model_name)
    print("Selection based on validation PR-AUC.")

    test_metrics = evaluate_model(
        best_model,
        X_test,
        y_test,
    )

    with mlflow.start_run(run_id=best_run_id):
        mlflow.log_metrics({
            f"test_{key}": value
            for key, value in test_metrics.items()
        })

        model_info = mlflow.sklearn.log_model(
            sk_model=best_model,
            name="model",
            input_example=X_train.head(5),
            skops_trusted_types=["sklearn.tree._tree.Tree"],
        )

    if test_metrics["pr_auc"] >= MIN_TEST_PR_AUC:
        registered_version = mlflow.register_model(
            model_uri=model_info.model_uri,
            name=REGISTERED_MODEL_NAME,
        )

        client = mlflow.MlflowClient()
        client.set_model_version_tag(
            name=REGISTERED_MODEL_NAME,
            version=registered_version.version,
            key="stage",
            value="candidate",
        )
        client.set_model_version_tag(
            name=REGISTERED_MODEL_NAME,
            version=registered_version.version,
            key="test_pr_auc",
            value=str(test_metrics["pr_auc"]),
        )

        print(
            f"Registered candidate model version: "
            f"{registered_version.version}"
        )
    else:
        print(
            f"Quality gate failed: test PR-AUC "
            f"{test_metrics['pr_auc']:.4f} is below "
            f"{MIN_TEST_PR_AUC:.4f}. Model not registered."
        )

    print("\nTest metrics:")
    print(json.dumps(test_metrics, indent=2))

    print("\nTest classification report:")
    print(
        classification_report(
            y_test,
            best_model.predict(X_test),
            zero_division=0,
        )
    )

    print("\nMLflow tracking URI:")
    print(mlflow.get_tracking_uri())


if __name__ == "__main__":
    main()