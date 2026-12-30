from fastapi import APIRouter

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check() -> dict:
    return {
        "status": "healthy",
        "service": "predictops-api",
    }


@router.get("/ready")
def readiness_check() -> dict:
    return {
        "status": "ready",
        "service": "predictops-api",
    }