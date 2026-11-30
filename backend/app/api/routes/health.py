from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.core.config import get_settings
from app.database.connection import check_database_health

router = APIRouter(tags=["system"])


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    database: str
    database_connected: bool
    ai_provider: str


@router.get("/health", response_model=HealthResponse)
def get_health() -> JSONResponse | HealthResponse:
    settings = get_settings()
    db_ok, db_backend = check_database_health()
    payload = HealthResponse(
        status="ok" if db_ok else "degraded",
        service=settings.app_name,
        version=settings.app_version,
        database=db_backend,
        database_connected=db_ok,
        ai_provider=settings.ai_provider,
    )
    if not db_ok:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload.model_dump(),
        )
    return payload
