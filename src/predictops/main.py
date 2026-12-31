
import time

from fastapi import FastAPI, Request
from prometheus_client import make_asgi_app

from predictops.api.routes.health import router as health_router
from predictops.api.routes.predictions import router as predictions_router
from predictops.core.config import get_settings
from predictops.core.logging import get_logger, setup_logging
from predictops.core.metrics import (
    API_REQUEST_DURATION,
    API_REQUESTS_TOTAL,
)

setup_logging()

settings = get_settings()
logger = get_logger(__name__)


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Event-driven predictive maintenance "
            "and MLOps platform."
        ),
    )

    app.include_router(health_router)
    app.include_router(
        predictions_router,
        prefix=settings.api_prefix,
    )

    @app.middleware("http")
    async def record_request_metrics(
        request: Request,
        call_next,
    ):
        if request.url.path == "/metrics":
            return await call_next(request)

        start_time = time.perf_counter()
        status_code = "500"

        try:
            response = await call_next(request)
            status_code = str(response.status_code)
            return response
        finally:
            duration = time.perf_counter() - start_time

            route = request.scope.get("route")
            endpoint = (
                getattr(route, "path", request.url.path)
                if route
                else request.url.path
            )

            API_REQUESTS_TOTAL.labels(
                method=request.method,
                endpoint=endpoint,
                status=status_code,
            ).inc()

            API_REQUEST_DURATION.labels(
                method=request.method,
                endpoint=endpoint,
            ).observe(duration)

    # Expose Prometheus metrics at /metrics.
    metrics_app = make_asgi_app()
    app.mount("/metrics", metrics_app)

    logger.info(
        "Starting %s in %s environment",
        settings.app_name,
        settings.environment,
    )

    return app


app = create_app()

