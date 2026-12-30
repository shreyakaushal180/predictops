
from fastapi import FastAPI

from predictops.api.routes.health import router as health_router
from predictops.api.routes.predictions import router as predictions_router
from predictops.core.config import get_settings
from predictops.core.logging import get_logger, setup_logging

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

    logger.info(
        "Starting %s in %s environment",
        settings.app_name,
        settings.environment,
    )

    return app


app = create_app()
