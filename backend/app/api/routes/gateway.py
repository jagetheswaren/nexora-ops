from datetime import datetime

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select

from app.core.config import get_settings
from app.database.connection import DbSession
from app.gateway.firewall import scan_untrusted_text
from app.gateway.pricing import MODEL_PRICING
from app.gateway.providers import ProviderUnavailableError, build_provider
from app.gateway.router import invoke_structured_llm
from app.models import LLMCall

router = APIRouter(prefix="/api/v1/gateway", tags=["gateway"])


class LLMCallOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    run_id: str | None
    agent_id: str
    provider: str
    model: str
    risk_tier: str
    input_tokens: int
    output_tokens: int
    cost_usd: float | None
    latency_ms: int
    replayed: bool
    status: str
    error_detail: str
    created_at: datetime


class FirewallScanRequest(BaseModel):
    text: str = Field(min_length=1)


class FirewallScanOut(BaseModel):
    safe: bool
    flagged_patterns: list[str]
    sanitized_text: str


class GatewayProbeSchema(BaseModel):
    summary: str
    confidence: float = Field(ge=0.0, le=1.0)


class GatewayTestCallRequest(BaseModel):
    agent_id: str = "orchestrator"
    prompt: str = "Summarize current SKU-210 stock delay status in one sentence."
    risk_score: float = Field(default=20.0, ge=0.0, le=100.0)
    complexity: str = "low"


class GatewayTestCallResponse(BaseModel):
    result: GatewayProbeSchema
    call: LLMCallOut


@router.get("/models")
def list_available_models() -> dict[str, object]:
    settings = get_settings()
    discovered: dict[str, list[str] | str] = {}
    for name in settings.fallback_provider_list:
        try:
            discovered[name] = build_provider(name, settings).list_models()
        except ProviderUnavailableError as exc:
            discovered[name] = str(exc)

    pricing = {
        model: {
            "input_per_1m": p.input_per_1m,
            "output_per_1m": p.output_per_1m,
            "source_url": p.source_url,
            "checked_date": p.checked_date,
        }
        for model, p in MODEL_PRICING.items()
    }
    return {"providers": discovered, "pricing": pricing}


@router.get("/calls", response_model=list[LLMCallOut])
def list_llm_calls(db: DbSession, limit: int = 100) -> list[LLMCall]:
    safe_limit = max(1, min(limit, 500))
    return list(
        db.scalars(select(LLMCall).order_by(LLMCall.created_at.desc()).limit(safe_limit)).all()
    )


@router.post("/firewall-scan", response_model=FirewallScanOut)
def scan_text(body: FirewallScanRequest) -> FirewallScanOut:
    res = scan_untrusted_text(body.text)
    return FirewallScanOut(
        safe=res.safe,
        flagged_patterns=res.flagged_patterns,
        sanitized_text=res.sanitized_text,
    )


@router.post("/test-call", response_model=GatewayTestCallResponse)
def execute_gateway_test_call(
    body: GatewayTestCallRequest,
    db: DbSession,
) -> GatewayTestCallResponse:
    firewall = scan_untrusted_text(body.prompt)
    if not firewall.safe:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Prompt rejected by input firewall: {firewall.flagged_patterns}",
        )
    try:
        parsed, row = invoke_structured_llm(
            db,
            agent_id=body.agent_id,
            prompt=firewall.sanitized_text,
            system_prompt="You are a precise enterprise operations assistant.",
            schema=GatewayProbeSchema,
            risk_score=body.risk_score,
            complexity=body.complexity,
        )
    except ProviderUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    return GatewayTestCallResponse(
        result=parsed,
        call=LLMCallOut.model_validate(row),
    )
