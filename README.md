<a id="predictops"></a>
<div align="center">

<img src="assets/banner.svg" alt="PredictOps" width="100%">

[![CI](https://github.com/shreyakaushal180/predictops/actions/workflows/ci.yml/badge.svg)](https://github.com/shreyakaushal180/predictops/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Kafka](https://img.shields.io/badge/Apache_Kafka-231F20?logo=apachekafka)
![React](https://img.shields.io/badge/React-19-20232A?logo=react)
![Docker](https://img.shields.io/badge/Docker_Compose-2496ED?logo=docker&logoColor=white)

[Quick start](#local-development) · [How it works](#architecture) · [API](#fastapi) · [Troubleshooting](#troubleshooting)

</div>

> [!WARNING]
> PredictOps is a development/reference platform built around the AI4I 2020 benchmark dataset. It is not a production safety system and should not be used as evidence that a model generalizes to real industrial machines.

<img src="assets/demo.svg" alt="Example prediction" width="100%">

## In plain words

Machines report readings such as temperature, speed, torque and tool wear. PredictOps estimates whether a machine is likely to fail, saves the answer, and shows it on a dashboard.

| 1. Send | 2. Check | 3. Predict | 4. Store | 5. View |
|:-:|:-:|:-:|:-:|:-:|
| Sensor readings arrive | Bad data is rejected | A model scores the risk | Results are saved | Dashboard and charts |

PredictOps is an end-to-end predictive maintenance and MLOps platform. It receives industrial sensor readings, validates them, publishes them to Kafka, processes them with a Kafka worker, predicts machine failure with an MLflow-managed scikit-learn model, stores durable prediction records in PostgreSQL, caches operational state in Redis, exposes a FastAPI API, and provides a React dashboard.

The repository includes local Docker Compose infrastructure, Kubernetes manifests, Prometheus/Grafana monitoring, an Airflow weekly training DAG, automated tests, CI, and scripts for simulation and operational checks.

## What the project does

PredictOps supports two prediction paths:

1. **Direct API predictions**
   - A client submits sensor readings to `POST /api/v1/predictions/failure`.
   - FastAPI validates the request with Pydantic.
   - The inference module loads a scikit-learn pipeline from MLflow or a local model path.
   - The API stores the reading and prediction in PostgreSQL.
   - The API returns the prediction, boolean failure status, and failure probability.

2. **Event-driven predictions**
   - The sensor simulator creates event envelopes and publishes them to Kafka.
   - A Kafka consumer validates each event.
   - Redis checks for a previously processed event ID.
   - PostgreSQL is checked as the durable source of truth.
   - The model predicts failure.
   - PostgreSQL stores the event-linked prediction.
   - Redis stores the latest machine reading and processed-event marker.
   - The Kafka offset is committed only after persistence and Redis updates succeed.

The React dashboard calls the API for health, aggregate statistics, prediction history, and direct predictions.

<img src="assets/divider.svg" alt="" width="100%">

## Architecture

<img src="assets/architecture.svg" alt="Animated PredictOps data flow" width="100%">

The Docker Compose deployment adds Nginx in front of the API, persistent volumes for PostgreSQL/Redis/Kafka, and Prometheus/Grafana. The React dashboard is a separate Vite application and is not a Compose service.

## Technology stack

| Area | Technology |
|---|---|
| Runtime | Python 3.12 |
| API | FastAPI, Uvicorn, Pydantic v2 |
| Configuration | Pydantic Settings, `.env` |
| Database | PostgreSQL 17, SQLAlchemy 2, psycopg |
| Event streaming | Apache Kafka / Confluent Kafka |
| Cache/deduplication | Redis 7 |
| Machine learning | scikit-learn, pandas, NumPy |
| Model tracking/registry | MLflow |
| Dashboard | React 19, TypeScript, Vite, Recharts, Lucide |
| Monitoring | Prometheus, Grafana |
| Orchestration | Docker Compose, Kubernetes |
| Workflow automation | Apache Airflow 3.4 |
| Testing/quality | Pytest, HTTPX, Ruff |
| CI | GitHub Actions |

## Repository structure

<details>
<summary><b>Show the folder tree</b></summary>

```text
predictops/
├── .github/workflows/ci.yml       # Python lint, tests, CI model, Docker build
├── airflow/Dockerfile             # Airflow runtime image
├── dags/
│   └── predictops_ml_training.py # Weekly validation/training DAG
├── deploy/
│   ├── grafana/                   # Datasource, dashboard provider, overview dashboard
│   ├── kubernetes/                # Namespace, ConfigMap, services, deployments, PVCs
│   ├── nginx/default.conf         # API reverse proxy
│   └── prometheus/prometheus.yml  # API and worker scrape targets
├── frontend/
│   ├── src/App.tsx                # Dashboard and prediction form
│   ├── src/App.css                # Dashboard styles
│   ├── vite.config.ts             # Vite dev server/proxy configuration
│   └── package.json               # React/TypeScript dependencies and scripts
├── infrastructure/                # Additional infrastructure files
├── migrations/                    # Migration-related project files
├── ml/
│   ├── data/ai4i2020.csv          # AI4I 2020 benchmark dataset
│   ├── inference/predict.py       # Model loading and prediction
│   └── training/train_baseline.py # Candidate training, evaluation, registration
├── scripts/
│   ├── create_ci_model.py         # Create a local model for CI/tests
│   ├── init_db.py                 # Create SQLAlchemy tables
│   ├── run_simulator.py           # Publish simulated sensor events
│   ├── run_worker.py              # Run the Kafka event processor
│   └── test_*.py                  # Operational integration checks
├── src/predictops/
│   ├── api/routes/                # Health and prediction routes
│   ├── cache/                     # Redis client and event store
│   ├── core/                      # Settings, logging, metrics
│   ├── db/                        # SQLAlchemy base, model, session factory
│   ├── messaging/                 # Kafka producer and consumer
│   ├── schemas/                   # Pydantic sensor/event schemas
│   ├── simulation/                # Machine and sensor simulator
│   └── workers/                   # Kafka event processor
├── tests/api/                     # FastAPI endpoint tests
├── Dockerfile                     # API/worker application image
├── docker-compose.yml             # Local complete infrastructure stack
├── pyproject.toml                 # Python package, dependencies, Ruff/Pytest config
├── mlflow.db                      # Local MLflow tracking database
└── mlruns/                        # Local MLflow run/model artifacts
```

Some directories in the repository are intentionally project scaffolding (`infrastructure/`, `migrations/`) and are not currently required by the primary Docker Compose or Kubernetes paths.

</details>

<img src="assets/divider.svg" alt="" width="100%">

## Machine learning

### Dataset

The training pipeline uses `ml/data/ai4i2020.csv`, the AI4I 2020 Predictive Maintenance Dataset. The target is `Machine failure`.

The model uses:

- `Air temperature [K]`
- `Process temperature [K]`
- `Rotational speed [rpm]`
- `Torque [Nm]`
- `Tool wear [min]`
- `Type` (`L`, `M`, or `H`)

The data is split into training, validation, and test sets with a fixed random state and stratification.

### Training

`ml/training/train_baseline.py`:

- Creates a scikit-learn `ColumnTransformer`.
- Standard-scales numeric features.
- One-hot encodes machine type.
- Trains Logistic Regression and Random Forest candidates.
- Logs parameters and validation metrics to MLflow.
- Selects the candidate with the highest validation PR-AUC.
- Evaluates the selected candidate on a held-out test set.
- Logs test metrics to the selected run.
- Registers the model as `predictops-failure-classifier` only when test PR-AUC meets `MIN_TEST_PR_AUC`.
- Tags registered candidates with `stage=candidate` and `test_pr_auc`.

The default quality gate is `MIN_TEST_PR_AUC=0.70`. A failed quality gate does not register the model.

### Inference

`ml/inference/predict.py`:

- Uses `MLFLOW_TRACKING_URI`, defaulting to `sqlite:///mlflow.db`.
- Loads `models:/predictops-failure-classifier/1` by default.
- Supports `PREDICTOPS_MODEL_PATH` for a local MLflow/sklearn model directory.
- Caches the loaded model with `functools.lru_cache`.
- Builds a pandas DataFrame in the exact feature-column order.
- Returns:

```json
{
  "failure_prediction": 0,
  "failure_detected": false,
  "failure_probability": 0.0123
}
```

> [!IMPORTANT]
> The model URI is fixed to version 1. A new registered version does not automatically become the inference version unless the code or deployment configuration is updated.

### Airflow training DAG

`dags/predictops_ml_training.py` defines `predictops_ml_training`:

- Schedule: weekly (`@weekly`)
- Catchup: disabled
- First task: validates required columns, row count, missing values, and target classes.
- Second task: runs `ml/training/train_baseline.py`.
- Retry: one retry after five minutes.
- Execution timeout: two hours.

The Compose `airflow` service runs Airflow standalone on port 8080. The DAG is bind-mounted into `/opt/airflow-data/dags`. The training script and project files are included in the Airflow image.

## Event processing

### Sensor event schema

The producer publishes `SensorReadingEvent` objects:

```json
{
  "event_id": "uuid",
  "event_version": "1.0",
  "machine_id": "MACHINE-M-001",
  "timestamp": "2027-01-01T22:27:32Z",
  "sensor_reading": {
    "Air temperature [K]": 300.0,
    "Process temperature [K]": 310.0,
    "Rotational speed [rpm]": 1500.0,
    "Torque [Nm]": 40.0,
    "Tool wear [min]": 100.0,
    "Type": "M"
  }
}
```

Pydantic validates:

- Event version exactly `"1.0"`
- Machine ID length
- Sensor field positivity/ranges
- Machine type exactly `L`, `M`, or `H`
- Timestamp format

### Kafka behavior

- Topic: `KAFKA_SENSOR_TOPIC`, default `sensor-readings`
- Consumer group: `KAFKA_CONSUMER_GROUP`
- Producer acknowledgements: `acks=all`
- Producer retries: 5
- Consumer offset reset: `earliest`
- Auto commit: disabled
- Manual commit: after successful database/Redis processing
- Consumer poll: one record at a time
- Invalid event: validation error is raised; the worker exits and the Kafka offset remains uncommitted

The producer uses the machine ID as the Kafka key, so events for the same machine are routed consistently to the same partition.

### Worker reliability flow

```mermaid
sequenceDiagram
    participant K as Kafka
    participant W as Worker
    participant R as Redis
    participant P as PostgreSQL
    participant M as Model
    K->>W: sensor event
    W->>R: already processed?
    alt duplicate in Redis
        W->>K: commit offset
    else not marked
        W->>P: event_id exists?
        opt new event
            W->>M: predict
            M-->>W: probability
            W->>P: insert record
        end
        W->>R: update latest reading, mark processed
        W->>K: commit offset
    end
```

`SensorEventProcessor._process_event()`:

1. Checks Redis for `predictops:processed:<event_id>`.
2. If present, commits the Kafka offset and returns.
3. Checks PostgreSQL for a record with the same `event_id`.
4. If absent, predicts failure and inserts a `SensorReadingRecord`.
5. If present, treats PostgreSQL as durable truth and skips duplicate inference.
6. Updates `predictops:machine:<machine_id>:latest` in Redis.
7. Marks the event processed in Redis.
8. Commits the Kafka offset.

Redis duplicate markers expire after 24 hours. Latest machine readings expire after one hour.

If Redis fails after PostgreSQL persistence, the Kafka offset remains uncommitted. On retry, PostgreSQL prevents duplicate inference/persistence, then Redis is updated and the offset is committed.

## Database

<details>
<summary><b>Show the table columns</b></summary>

SQLAlchemy table: `sensor_readings`

| Column | Type | Notes |
|---|---|---|
| `id` | Integer | Primary key |
| `event_id` | UUID | Nullable, unique; direct API predictions use `NULL` |
| `air_temperature` | Float | Sensor reading |
| `process_temperature` | Float | Sensor reading |
| `rotational_speed` | Float | Sensor reading |
| `torque` | Float | Sensor reading |
| `tool_wear` | Float | Sensor reading |
| `machine_type` | String(1) | `L`, `M`, or `H` |
| `failure_prediction` | Boolean | Model class |
| `failure_probability` | Float | Probability of failure |
| `created_at` | Timestamp | Database server default |

`scripts/init_db.py` calls `Base.metadata.create_all()` to create tables. This is suitable for development/reference setup but does not provide schema migration/versioning. The repository has a `migrations/` directory, but the primary setup does not currently invoke a migration framework.

</details>

## FastAPI

Application factory: `src/predictops/main.py`

- Title/version/settings come from Pydantic Settings.
- Routes are included under `settings.api_prefix`.
- Prometheus metrics are mounted at `/metrics`.
- HTTP request metrics are recorded for all routes except `/metrics`.
- API and worker share the same application image.

### Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Static healthy status |
| GET | `/ready` | Static ready status |
| GET | `/metrics` | Prometheus metrics |
| POST | `/api/v1/predictions/failure` | Validate sensor readings, predict, persist, return result |
| GET | `/api/v1/predictions/history` | Paginated newest-first prediction history |
| GET | `/api/v1/predictions/stats` | Aggregate prediction counts/rates |
| GET | `/docs` | Swagger UI |
| GET | `/redoc` | ReDoc |

> [!IMPORTANT]
> `/ready` currently returns static readiness. It does not actively check PostgreSQL, Redis, Kafka, or model loading.

### Direct prediction request

```json
{
  "Air temperature [K]": 300.0,
  "Process temperature [K]": 310.0,
  "Rotational speed [rpm]": 1500,
  "Torque [Nm]": 40.0,
  "Tool wear [min]": 100,
  "Type": "M"
}
```

Response:

```json
{
  "failure_prediction": 0,
  "failure_detected": false,
  "failure_probability": 0.0123
}
```

### History and stats

- History accepts `limit` from 1 to 100 and `offset` >= 0.
- History is ordered by `created_at` descending.
- Stats returns total predictions, failures, normal predictions, failure rate, and average failure probability.
- Direct API predictions have `event_id=NULL`.
- Worker predictions have an event UUID.

## React dashboard

`frontend/src/App.tsx` is a React dashboard with:

- API health display
- Total predictions
- Failure/normal counts
- Failure rate
- Average failure probability
- Direct prediction form
- Prediction result
- Latest 20 history records
- Error handling

The dashboard uses relative URLs (`/health`, `/api/v1/...`) so the Vite development proxy or a production reverse proxy must route them to FastAPI.

### Current frontend proxy caveat

> [!IMPORTANT]
> `frontend/vite.config.ts` currently proxies `/api`, `/health`, and `/ready` to `http://127.0.0.1:8001`. The FastAPI API listens on port 8000, while the worker metrics server listens on port 8001. Therefore, for the current frontend to reach the API, change the Vite proxy target to `http://127.0.0.1:8000`.

The dashboard is not built into the Docker Compose `api` image and is not served by Compose Nginx. Run it separately with Vite for development or build it and host the `dist/` files behind a suitable web server/reverse proxy.

## Configuration

<details>
<summary><b>Show all environment variables</b></summary>

The Python application reads environment variables and `.env` through Pydantic Settings.

| Variable | Default | Purpose |
|---|---|---|
| `APP_NAME` | `PredictOps` | FastAPI title |
| `APP_VERSION` | `0.1.0` | FastAPI version |
| `ENVIRONMENT` | `development` | Environment label |
| `LOG_LEVEL` | `INFO` | Logging level |
| `API_PREFIX` | `/api/v1` | Prediction route prefix |
| `POSTGRES_DB` | `predictops` | Database name |
| `POSTGRES_USER` | `predictops_user` | Database user |
| `POSTGRES_PASSWORD` | required | Database password |
| `POSTGRES_HOST` | `localhost` | Database host |
| `POSTGRES_PORT` | `5433` | Local host port |
| `KAFKA_BOOTSTRAP_SERVERS` | `localhost:9092` | Kafka brokers |
| `KAFKA_SENSOR_TOPIC` | `sensor-readings` | Sensor event topic |
| `KAFKA_CONSUMER_GROUP` | `predictops-consumer-group` | Consumer group |
| `REDIS_HOST` | `localhost` | Redis host |
| `REDIS_PORT` | `6379` | Redis port |
| `REDIS_DB` | `0` | Redis database |
| `MLFLOW_TRACKING_URI` | `sqlite:///mlflow.db` | MLflow tracking URI |
| `PREDICTOPS_MODEL_PATH` | unset | Local model path override |
| `MIN_TEST_PR_AUC` | `0.70` | Training quality gate |

Copy `.env.example` to `.env` and set a real database password:

```powershell
Copy-Item .env.example .env
```

Do not commit real credentials. `.env` is ignored by Git.

</details>

<img src="assets/divider.svg" alt="" width="100%">

## Local development

### Prerequisites

- Python 3.12
- Git
- Docker Desktop with Compose
- Node.js/npm for the frontend
- Kubernetes/kubectl only for Kubernetes deployment

### Python environment

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev,ml]"
```

The `dev` extra installs Pytest, HTTPX, and Ruff. The `ml` extra installs pandas, NumPy, scikit-learn, and MLflow.

### Docker Compose quick start

> [!TIP]
> New here? Start with this section. You only need Docker Desktop with Compose.

```powershell
Copy-Item .env.example .env
docker compose up -d --build
docker compose ps
```

Initialize the database tables:

```powershell
docker compose exec api python scripts/init_db.py
```

Compose services:

| Service | Host address |
|---|---|
| API through Nginx | http://localhost |
| API direct container port | internal `api:8000` |
| PostgreSQL | localhost:5433 |
| Redis | localhost:6379 |
| Kafka | localhost:9092 |
| Prometheus | http://localhost:9091 |
| Grafana | http://localhost:3001 |
| Airflow standalone | http://localhost:8080 |

The API direct container port is not published to the host. Use Nginx at port 80 or run Uvicorn locally on port 8000.

Grafana provisioning uses the Prometheus datasource and the PredictOps overview dashboard.

### Run the API locally

With PostgreSQL running and `.env` configured:

```powershell
python scripts/init_db.py
uvicorn predictops.main:app --host 127.0.0.1 --port 8000 --reload
```

API documentation:

- http://127.0.0.1:8000/docs
- http://127.0.0.1:8000/redoc

### Run the worker and simulator

Start Kafka, PostgreSQL, and Redis first.

```powershell
python scripts/run_worker.py
```

In another terminal:

```powershell
python scripts/run_simulator.py
```

The simulator creates:

- A normal `L` machine
- A degrading `M` machine
- A critical `H` machine

The simulator uses real failure examples from `ai4i2020.csv` as targets/templates.

### Run the React dashboard

```powershell
cd frontend
npm install
npm run dev
```

Vite listens on port 5173. Before using the dashboard, change the proxy target in `frontend/vite.config.ts` from port 8001 to port 8000.

Build the dashboard:

```powershell
cd frontend
npm run build
npm run lint
```

## Training and model registration

Run baseline training locally:

```powershell
python ml/training/train_baseline.py
```

The default tracking URI is the repository `mlflow.db`. MLflow run/model artifacts are stored under `mlruns/`.

Run with a custom quality gate:

```powershell
$env:MIN_TEST_PR_AUC = "0.75"
python ml/training/train_baseline.py
```

Run the CI model generator:

```powershell
$env:PREDICTOPS_MODEL_PATH = "mlruns/ci-model"
python scripts/create_ci_model.py
```

The CI workflow creates this local model before running tests.

## Tests and CI

Run all tests:

```powershell
python -m pytest -q
```

Run Ruff:

```powershell
ruff check .
```

Validate Compose:

```powershell
docker compose config --quiet
```

The GitHub Actions workflow `.github/workflows/ci.yml`:

- Runs on pushes/PRs to `main` and manual dispatch.
- Uses Python 3.12.
- Starts PostgreSQL 17.
- Installs `.[dev,ml]`.
- Runs Ruff.
- Creates a temporary CI model.
- Initializes database tables.
- Runs Pytest.
- Builds the Docker image.

Tests currently cover FastAPI health/prediction endpoints, validation, history pagination, and stats behavior. Operational scripts under `scripts/test_*.py` are manual integration checks, not the primary Pytest suite.

## Prometheus and Grafana

Prometheus scrapes:

- API `/metrics` on `api:8000`
- Worker `/metrics` on `worker:8001`

Metrics include:

- API request count and duration
- Prediction count by label
- Failure probability histogram
- Worker event processing count/status
- Event processing duration
- Kafka consumer running gauge

Grafana is provisioned with:

- Prometheus datasource at `http://prometheus:9090`
- PredictOps overview dashboard
- Dashboard refresh every 10 seconds

The dashboard includes API requests/sec, prediction totals, failure probability, event processing, and Kafka consumer status.

## Kubernetes

<details>
<summary><b>Show deployment steps</b></summary>

Manifests are under `deploy/kubernetes/`.

Included resources:

- `predictops` namespace
- ConfigMap
- API deployment/service
- Worker deployment
- PostgreSQL deployment/service/PVC
- Redis deployment/service/PVC
- Kafka headless service/Confluent StatefulSet/PVC
- Original Kafka PVC retained for compatibility

The active Confluent Kafka StatefulSet uses `kafka-confluent-data`.

### Kubernetes development deployment

The manifests target Docker Desktop Kubernetes and use `image: predictops:latest` with `imagePullPolicy: Never`.

Build the image:

```powershell
docker build -t predictops:latest .
```

Create namespace and secret:

```powershell
kubectl apply -f deploy/kubernetes/namespace.yaml
kubectl create secret generic predictops-secrets `
  --namespace predictops `
  --from-literal=POSTGRES_DB=predictops `
  --from-literal=POSTGRES_USER=predictops_user `
  --from-literal=POSTGRES_PASSWORD='YOUR_STRONG_PASSWORD'
```

Apply configuration/storage:

```powershell
kubectl apply -f deploy/kubernetes/configmap.yaml
kubectl apply -f deploy/kubernetes/postgres-pvc.yaml
kubectl apply -f deploy/kubernetes/redis-pvc.yaml
kubectl apply -f deploy/kubernetes/kafka-confluent-pvc.yaml
```

Deploy infrastructure:

```powershell
kubectl apply -f deploy/kubernetes/postgres-service.yaml
kubectl apply -f deploy/kubernetes/redis-service.yaml
kubectl apply -f deploy/kubernetes/kafka-service.yaml
kubectl apply -f deploy/kubernetes/postgres-deployment.yaml
kubectl apply -f deploy/kubernetes/redis-deployment.yaml
kubectl apply -f deploy/kubernetes/kafka-statefulset.yaml
```

Deploy API/worker:

```powershell
kubectl apply -f deploy/kubernetes/api-service.yaml
kubectl apply -f deploy/kubernetes/api-deployment.yaml
kubectl apply -f deploy/kubernetes/worker-deployment.yaml
```

Initialize tables after the API pod exists:

```powershell
kubectl exec deployment/predictops-api -n predictops -- python scripts/init_db.py
```

Verify:

```powershell
kubectl get all -n predictops
kubectl get pvc -n predictops
kubectl port-forward service/predictops-api 8000:8000 -n predictops
```

The API deployment has liveness/readiness probes. The worker exposes metrics port 8001, but Kubernetes monitoring resources are not included.

</details>

## Operational scripts

<details>
<summary><b>Show the script list</b></summary>

| Script | Purpose |
|---|---|
| `scripts/init_db.py` | Create SQLAlchemy tables |
| `scripts/run_simulator.py` | Start the Kafka sensor simulator |
| `scripts/run_worker.py` | Start the Kafka event processor |
| `scripts/create_ci_model.py` | Create a local sklearn model for CI/tests |
| `scripts/test_db.py` | Check database connectivity/table behavior |
| `scripts/test_redis.py` | Check Redis connectivity/event store |
| `scripts/test_event_store.py` | Exercise processed-event/latest-reading Redis keys |
| `scripts/test_kafka_producer.py` | Publish a test event |
| `scripts/test_kafka_consumer.py` | Consume/validate a test event |
| `scripts/test_idempotency.py` | Exercise duplicate event behavior |
| `scripts/test_simulator_scenarios.py` | Exercise simulator scenario generation |
| `scripts/test_real_failure_predictions.py` | Run real failure samples through inference |

These scripts are operational checks and examples. They are not a substitute for the Pytest suite.

</details>

## Reliability and limitations

<details>
<summary><b>Show features and known limits</b></summary>

### Current reliability features

- Pydantic validation
- Redis duplicate-event markers
- PostgreSQL durable event uniqueness
- Manual Kafka offset commits
- Database transaction/offset ordering
- Kafka producer `acks=all`
- Redis TTLs
- PostgreSQL connection pre-ping
- Cached model loading
- API/worker Prometheus metrics
- Docker health checks
- Kubernetes probes/resource requests/limits
- Persistent volumes for Kafka/PostgreSQL/Redis

### Current limitations

- Single Kafka broker and replication factor 1
- Single PostgreSQL/Redis/Kubernetes replica
- Kubernetes is development-oriented, not HA
- No Kubernetes Prometheus/Grafana manifests
- No production secret manager
- No TLS/mTLS or authentication/authorization on API
- No API rate limiting
- `/ready` is static and does not check dependencies
- MLflow model URI is fixed to version 1
- AI4I dataset is benchmark data, not real production telemetry
- Direct API predictions do not include a machine ID or event ID
- The React dashboard is separate from Compose/Kubernetes
- The frontend Vite proxy currently targets worker metrics port 8001
- The Dockerfile includes MLflow artifacts through a Windows-style artifact path
- SQLAlchemy `create_all()` is development schema setup, not migrations
- No production disaster recovery/backup strategy
- No production security hardening or network policies

</details>

<img src="assets/divider.svg" alt="" width="100%">

## Troubleshooting

### API cannot connect to PostgreSQL

- Confirm `POSTGRES_HOST`, `POSTGRES_PORT`, user, password, and database.
- For local Python, the default host port is 5433.
- For Docker Compose API container, Compose sets host `postgres` and port `5432`.
- Run `docker compose ps` and check PostgreSQL health.

### API prediction fails with model loading error

- Confirm `MLFLOW_TRACKING_URI`.
- Confirm `mlflow.db` and `mlruns/` exist.
- Confirm model version 1 exists under `predictops-failure-classifier`.
- Or set `PREDICTOPS_MODEL_PATH` to a valid local model directory.
- Run `scripts/create_ci_model.py` for a local CI model.

### Worker does not process events

- Confirm Kafka is reachable.
- Confirm topic and consumer group environment values.
- Confirm PostgreSQL and Redis are healthy.
- Check worker logs.
- Check Kafka offset/group status.
- Invalid event validation raises and terminates the worker; correct the event and restart.

### Frontend cannot reach API

- Start FastAPI on port 8000.
- Change `frontend/vite.config.ts` proxy target from 8001 to 8000.
- Restart the Vite dev server after configuration changes.
- Confirm `/health` and `/api/v1/predictions/stats` are reachable.

### Docker Compose API database table missing

Run:

```powershell
docker compose exec api python scripts/init_db.py
```

### Kubernetes image unavailable

The Kubernetes manifests use `imagePullPolicy: Never`. Build `predictops:latest` and make it available in the Docker Desktop Kubernetes node/container runtime. The existing README/Kubernetes workflow may require `docker save`, `docker cp`, and `ctr -n k8s.io images import` for containerd-based Docker Desktop nodes.

## Security

The repository is a development/reference platform:

- Keep database passwords and secrets out of source control.
- Create Kubernetes secrets separately.
- Use a production secret manager for real deployments.
- Add authentication/authorization to the API.
- Add TLS/mTLS and network policies.
- Restrict Kafka/Redis/PostgreSQL network access.
- Use least-privilege database users.
- Add backups and disaster recovery.
- Review MLflow artifact/model access.
- Do not expose Prometheus/Grafana or Airflow without access control.

## Repository

GitHub: https://github.com/shreyakaushal180/predictops

---

PredictOps — event-driven predictive maintenance from sensor readings to model-backed decisions.

<div align="center">

[Back to top](#predictops)

</div>
