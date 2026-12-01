import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.agents import router as agents_router
from app.api.routes.gateway import router as gateway_router
from app.api.routes.governance import router as governance_router
from app.api.routes.health import router as health_router
from app.api.routes.operations import router as operations_router
from app.api.routes.slice1 import router as slice1_router
from app.api.routes.slice3 import router as slice3_router
from app.api.routes.slice4 import router as slice4_router
from app.core.config import configure_logging, get_settings

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger("nexora.startup")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    current = get_settings()
    gemini_len = len(current.gemini_api_key.strip())
    logger.info(
        "AI gateway startup check: GEMINI_API_KEY length=%d -> primary=%s, chain=%s",
        gemini_len,
        current.effective_ai_provider,
        ",".join(current.fallback_provider_list),
    )
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Autonomous Enterprise Operations Platform API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(agents_router)
app.include_router(operations_router)
app.include_router(governance_router)
app.include_router(gateway_router)
app.include_router(slice1_router)
app.include_router(slice3_router)
app.include_router(slice4_router)
