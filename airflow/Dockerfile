FROM apache/airflow:3.4.1-python3.12

USER root

ENV PYTHONPATH=/opt/airflow/project

COPY pyproject.toml README.md /opt/airflow/project/
COPY src/ /opt/airflow/project/src/
COPY ml/ /opt/airflow/project/ml/
COPY scripts/ /opt/airflow/project/scripts/

RUN chown -R airflow:root /opt/airflow/project \
    && mkdir -p /C:/Users/LENOVO/predictops \
    && ln -s /opt/airflow-data/mlruns /C:/Users/LENOVO/predictops/mlruns \
    && mkdir -p /opt/airflow-data \
    && chown airflow:root /opt/airflow-data

USER airflow

WORKDIR /opt/airflow/project

ARG AIRFLOW_VERSION=3.4.1
ARG PYTHON_VERSION=3.12

RUN pip install --no-cache-dir \
    --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-${AIRFLOW_VERSION}/constraints-${PYTHON_VERSION}.txt" \
    ".[ml]"
