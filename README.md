# PredictOps — Event-Driven Predictive Maintenance & MLOps Platform

PredictOps is an end-to-end predictive maintenance platform that processes industrial sensor events, predicts machine failures using a machine learning model, and stores event and prediction data for monitoring and analysis.

The project combines machine learning, event-driven architecture, containerization, observability, and Kubernetes orchestration.

## Architecture

```text
Industrial Sensor Simulator
           |
           v
      Apache Kafka
           |
           v
    Kafka Consumer
           |
           v
    Event Validation
       (Pydantic)
           |
           v
    Redis Event Store
    (Deduplication)
           |
           v
   ML Model Inference
       (MLflow)
           |
           v
      PostgreSQL
           |
           v
     FastAPI Service
           |
           v
    Prediction API
```

Prometheus and Grafana provide metrics collection and visualization in the Docker Compose deployment.

## Technology Stack

| Area | Technologies |
|---|---|
| Language | Python 3.12 |
| Machine Learning | Scikit-learn, Pandas, NumPy |
| Experiment Tracking | MLflow |
| API | FastAPI, Pydantic |
| Event Streaming | Apache Kafka |
| Caching and Deduplication | Redis |
| Database | PostgreSQL |
| Containerization | Docker, Docker Compose |
| Orchestration | Kubernetes |
| Monitoring | Prometheus, Grafana |
| Testing and Quality | Pytest, Ruff |

## Machine Learning

PredictOps uses the AI4I 2020 Predictive Maintenance Dataset.

The model predicts machine failure using:

- Air temperature
- Process temperature
- Rotational speed
- Torque
- Tool wear
- Machine type

The training pipeline includes preprocessing, model comparison, validation-based model selection, and MLflow experiment tracking and model registration.

The selected model is registered as:

`predictops-failure-classifier`

The inference service loads the registered model and returns a failure prediction and probability.

**Important:** The model is trained on the AI4I dataset. Its performance should not be interpreted as proof of generalization to unseen industrial machines or real-world failure rates.

## Event Processing

Sensor events are published to Kafka using the `sensor-readings` topic.

Each event includes:

- Unique event ID
- Event version
- Machine ID
- Timestamp
- Sensor measurements

The consumer validates events using Pydantic, checks Redis for previously processed event IDs, performs inference, persists predictions in PostgreSQL, updates the latest machine reading in Redis, and commits the Kafka offset.

Redis uses:
- A 24-hour TTL for processed-event markers.
- A 1-hour TTL for latest machine readings.

PostgreSQL provides durable event and prediction records.

## Project Structure

```text
predictops/
├── deploy/
│   └── kubernetes/
├── ml/
│   ├── data/
│   ├── features/
│   ├── inference/
│   ├── registry/
│   └── training/
├── scripts/
├── src/
│   └── predictops/
│       ├── api/
│       ├── cache/
│       ├── core/
│       ├── db/
│       ├── messaging/
│       ├── schemas/
│       └── workers/
├── tests/
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
└── README.md
```

## Local Development

### Prerequisites

- Python 3.12
- Docker Desktop
- Git

### 1. Clone the repository

```bash
git clone https://github.com/shreyakaushal180/predictops.git
cd predictops
```

### 2. Create a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -e ".[dev,ml]"
```

### 4. Configure environment variables

```powershell
Copy-Item .env.example .env
```

Update the database password and other settings in `.env` as required.

### 5. Start the Docker Compose environment

```powershell
docker compose up -d --build
```

Check service status:

```powershell
docker compose ps
```

The local monitoring interfaces are:

| Service | Address |
|---|---|
| API (through Nginx) | http://localhost |
| Prometheus | http://localhost:9091 |
| Grafana | http://localhost:3001 |

## Kubernetes Deployment

The Kubernetes manifests are located in `deploy/kubernetes/`.

The deployment includes:
- Kafka StatefulSet
- PostgreSQL Deployment
- Redis Deployment
- PredictOps API Deployment
- PredictOps Worker Deployment
- Internal Kubernetes Services
- Persistent Volume Claims
- ConfigMap-based configuration

The documented deployment targets Docker Desktop Kubernetes.

### 1. Enable Kubernetes

Enable Kubernetes in Docker Desktop and verify the cluster:

```powershell
kubectl config use-context docker-desktop
kubectl get nodes
```

### 2. Build the application image

```powershell
docker build -t predictops:latest .
```

The API and worker deployments use:

```yaml
image: predictops:latest
imagePullPolicy: Never
```

Therefore, the image must be available in the Kubernetes node's container runtime before deploying the application.

For the Docker Desktop containerd setup, the image can be transferred into the Kubernetes node's image store using `docker save`, `docker cp`, and `ctr -n k8s.io images import`. The node container can be identified using:

```powershell
docker ps --filter name=desktop-control-plane
```

### 3. Create the namespace

```powershell
kubectl apply -f deploy/kubernetes/namespace.yaml
```

### 4. Create Kubernetes Secrets

Database credentials are intentionally not stored in the ConfigMap or committed as a Kubernetes Secret manifest.

Create the Secret separately:

```powershell
kubectl create secret generic predictops-secrets `
  --namespace predictops `
  --from-literal=POSTGRES_DB=predictops `
  --from-literal=POSTGRES_USER=predictops_user `
  --from-literal=POSTGRES_PASSWORD='YOUR_STRONG_PASSWORD'
```

Use the same credentials when configuring the database client.

### 5. Apply configuration and storage

```powershell
kubectl apply -f deploy/kubernetes/configmap.yaml

kubectl apply -f deploy/kubernetes/postgres-pvc.yaml
kubectl apply -f deploy/kubernetes/redis-pvc.yaml
kubectl apply -f deploy/kubernetes/kafka-confluent-pvc.yaml
```

The repository also retains `kafka-pvc.yaml` for the original Kafka storage configuration. The active Confluent Kafka StatefulSet uses `kafka-confluent-data`.

### 6. Deploy infrastructure services

```powershell
kubectl apply -f deploy/kubernetes/postgres-service.yaml
kubectl apply -f deploy/kubernetes/redis-service.yaml
kubectl apply -f deploy/kubernetes/kafka-service.yaml

kubectl apply -f deploy/kubernetes/postgres-deployment.yaml
kubectl apply -f deploy/kubernetes/redis-deployment.yaml
kubectl apply -f deploy/kubernetes/kafka-statefulset.yaml
```

Wait for infrastructure readiness:

```powershell
kubectl rollout status deployment/postgres -n predictops
kubectl rollout status deployment/redis -n predictops
kubectl rollout status statefulset/kafka -n predictops
```

### 7. Initialize the database

Create the application tables:

```powershell
kubectl exec deployment/predictops-api -n predictops -- python scripts/init_db.py
```

### 8. Deploy the API and worker

```powershell
kubectl apply -f deploy/kubernetes/api-service.yaml
kubectl apply -f deploy/kubernetes/api-deployment.yaml
kubectl apply -f deploy/kubernetes/worker-deployment.yaml
```

Wait for readiness:

```powershell
kubectl rollout status deployment/predictops-api -n predictops
kubectl rollout status deployment/predictops-worker -n predictops
```

### 9. Verify the deployment

```powershell
kubectl get all -n predictops
kubectl get pvc -n predictops
kubectl get nodes
```

Check API health:

```powershell
kubectl port-forward service/predictops-api 8000:8000 -n predictops
```

In another terminal:

```powershell
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod http://localhost:8000/ready
```

API documentation:

http://localhost:8000/docs

### 10. Inspect logs

```powershell
kubectl logs deployment/predictops-api -n predictops
kubectl logs deployment/predictops-worker -n predictops
kubectl logs statefulset/kafka -n predictops
```

## API

### Health check

`GET /health`

### Readiness check

`GET /ready`

### Failure prediction

`POST /api/v1/predictions/failure`

Example request:

```json
{
  "Air temperature [K]": 300.0,
  "Process temperature [K]": 310.0,
  "Rotational speed [rpm]": 1500,
  "Torque [Nm]": 40.0,
  "Tool wear [min]": 120,
  "Type": "M"
}
```

The API returns the failure prediction, detection status, and predicted failure probability.

## Testing and Code Quality

Run lint checks:

```powershell
ruff check .
```

Run automated tests:

```powershell
python -m pytest -q
```

Validate Docker Compose configuration:

```powershell
docker compose config --quiet
```

## Observability

The Docker Compose deployment includes Prometheus and Grafana.

Metrics cover:
- Prediction counts
- Failure probability
- Event processing success and failure
- Event processing duration
- Kafka consumer running status

Grafana provides a PredictOps system overview dashboard.

## Reliability Features

- Pydantic event validation
- Redis-based duplicate-event detection
- PostgreSQL persistence
- Manual Kafka offset commits
- Persistent storage for Kafka, PostgreSQL, and Redis
- API health and readiness probes
- Kubernetes resource requests and limits
- Cached ML model loading

## Current Scope and Limitations

- The Kubernetes deployment is configured for a single-node development cluster.
- Kafka uses a single broker with replication factor 1.
- PostgreSQL and Redis use single replicas.
- Kubernetes monitoring manifests are not currently included; Prometheus and Grafana are provided through Docker Compose.
- The AI4I dataset is a benchmark dataset, not a substitute for production machine telemetry.
- Production deployment would require additional work around secrets management, high availability, security, scaling, and disaster recovery.

## Repository

GitHub: https://github.com/shreyakaushal180/predictops

---

**PredictOps — From industrial sensor events to predictive maintenance decisions.**