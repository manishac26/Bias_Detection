from __future__ import annotations

from fastapi import APIRouter, Request
from sqlalchemy import text

from app.schemas.bias import HealthResponse

router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    settings = request.app.state.settings
    model_service = request.app.state.model_service
    status = model_service.status()

    database = "ok"
    try:
        with request.app.state.engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:  # noqa: BLE001 - health checks must not crash
        database = "unavailable"

    return HealthResponse(
        status="ok" if database == "ok" and status["available"] else "degraded",
        service=settings.app_name,
        version=settings.app_version,
        model_available=status["available"],
        model_demo_mode=status["demonstration_mode"],
        database=database,
    )
