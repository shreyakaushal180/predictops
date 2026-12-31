from prometheus_client import Counter, Gauge, Histogram

# API metrics
API_REQUESTS_TOTAL = Counter(
    "predictops_api_requests_total",
    "Total number of HTTP requests",
    ["method", "endpoint", "status"],
)

API_REQUEST_DURATION = Histogram(
    "predictops_api_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint"],
)

# Prediction metrics
PREDICTIONS_TOTAL = Counter(
    "predictops_predictions_total",
    "Total number of predictions",
    ["prediction"],
)

FAILURE_PROBABILITY = Histogram(
    "predictops_failure_probability",
    "Distribution of predicted machine failure probabilities",
    buckets=(0.01, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9, 1.0),
)

# Kafka worker metrics
EVENTS_PROCESSED_TOTAL = Counter(
    "predictops_events_processed_total",
    "Total number of sensor events processed",
    ["status"],
)

EVENT_PROCESSING_DURATION = Histogram(
    "predictops_event_processing_duration_seconds",
    "Sensor event processing duration in seconds",
)

KAFKA_CONSUMER_RUNNING = Gauge(
    "predictops_kafka_consumer_running",
    "Whether the Kafka consumer is currently running",
)