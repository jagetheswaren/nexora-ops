import logging
import threading
import time
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.gateway.pricing import estimate_cost_usd
from app.gateway.providers import (
    LLMProvider,
    ProviderResponse,
    ProviderUnavailableError,
    RateLimitError,
    build_provider,
)
from app.gateway.recorder import load_fixture, save_fixture
from app.gateway.security import redact_secrets
from app.models import LLMCall

T = TypeVar("T", bound=BaseModel)
logger = logging.getLogger("nexora.gateway")

# Serializes outbound requests with a light interval to respect free-tier burst caps.
_QUEUE_LOCK = threading.Lock()
_LAST_CALL_TS = 0.0
MIN_REQUEST_GAP_SECONDS = 0.25


class StructuredOutputError(ValueError):
    """Raised after structured JSON validation fails across retries."""


def _pick_from_catalog(catalog: list[str], preferred_substrings: tuple[str, ...]) -> str | None:
    for needle in preferred_substrings:
        for candidate in catalog:
            if needle in candidate.lower():
                return candidate
    return catalog[0] if catalog else None


def select_model(
    provider: LLMProvider,
    *,
    risk_score: float,
    complexity: str,
    settings: Settings,
) -> tuple[str, str]:
    high = risk_score >= 35.0 or complexity == "high"
    tier = "high" if high else "low"
    catalog = provider.list_models()

    if provider.name == "gemini":
        prefs = (
            ("gemini-4-neon", "gemini-4-hydrogen", "gemini-3.1-pro", "pro")
            if high
            else ("gemini-3.8-flash", "gemini-4-hydrogen", "flash")
        )
        return (_pick_from_catalog(catalog, prefs) or "gemini-3.8-flash"), tier

    if provider.name == "anthropic":
        prefs = ("sonnet", "opus") if high else ("haiku",)
        return (_pick_from_catalog(catalog, prefs) or "claude-haiku-5-5"), tier

    if provider.name == "ollama":
        default_model = settings.ollama_model_strong if high else settings.ollama_model_fast
        if default_model in catalog:
            return default_model, tier
        return (catalog[0] if catalog else default_model), tier

    return (catalog[0] if catalog else "unknown"), tier


def _log_call(
    db: Session,
    *,
    run_id: str | None,
    agent_id: str,
    provider: str,
    model: str,
    risk_tier: str,
    input_tokens: int,
    output_tokens: int,
    cost_usd: float | None,
    latency_ms: int,
    replayed: bool,
    status: str,
    error_detail: str = "",
) -> LLMCall:
    settings = get_settings()
    safe_error = redact_secrets(
        error_detail,
        extra_secrets=(
            settings.gemini_api_key,
            settings.anthropic_api_key,
            settings.openai_api_key,
        ),
    )
    row = LLMCall(
        run_id=run_id,
        agent_id=agent_id,
        provider=provider,
        model=model,
        risk_tier=risk_tier,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cost_usd=cost_usd,
        latency_ms=latency_ms,
        replayed=replayed,
        status=status,
        error_detail=safe_error,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def _call_with_backoff_and_guard(
    provider: LLMProvider,
    *,
    prompt: str,
    system_prompt: str,
    model: str,
    schema: type[T],
    backoff_base_s: float,
    max_rate_retries: int,
) -> tuple[T, ProviderResponse]:
    global _LAST_CALL_TS

    def _invoke(text_prompt: str) -> ProviderResponse:
        global _LAST_CALL_TS
        for attempt in range(max_rate_retries + 1):
            with _QUEUE_LOCK:
                wait_gap = MIN_REQUEST_GAP_SECONDS - (time.monotonic() - _LAST_CALL_TS)
                if wait_gap > 0 and backoff_base_s > 0:
                    time.sleep(wait_gap)
                _LAST_CALL_TS = time.monotonic()
            try:
                return provider.generate(
                    prompt=text_prompt, system_prompt=system_prompt, model=model, schema=schema
                )
            except RateLimitError:
                if attempt >= max_rate_retries:
                    raise
                if backoff_base_s > 0:
                    time.sleep(backoff_base_s * (2**attempt))
        raise RateLimitError("Rate limit retries exhausted")

    res = _invoke(prompt)
    try:
        return schema.model_validate_json(res.text), res
    except ValidationError as first_err:
        retry_prompt = (
            f"{prompt}\n\nPrevious JSON was invalid: {first_err}. Fix and return valid JSON."
        )
        res2 = _invoke(retry_prompt)
        try:
            return schema.model_validate_json(res2.text), res2
        except ValidationError as second_err:
            raise StructuredOutputError(
                f"Structured validation failed after 1 retry: {second_err}"
            ) from second_err


def invoke_structured_llm(
    db: Session,
    *,
    agent_id: str,
    prompt: str,
    system_prompt: str,
    schema: type[T],
    risk_score: float = 15.0,
    complexity: str = "low",
    run_id: str | None = None,
    use_replay_fixture: bool = False,
    fixture_dir: Path | None = None,
    record_fixture: bool = False,
    custom_providers: list[LLMProvider] | None = None,
    backoff_base_s: float = 0.5,
    max_rate_retries: int = 2,
) -> tuple[T, LLMCall]:
    settings = get_settings()
    started = time.perf_counter()

    if use_replay_fixture:
        kwargs = {"fixture_dir": fixture_dir} if fixture_dir else {}
        cached = load_fixture(
            agent_id=agent_id, prompt=prompt, schema_name=schema.__name__, **kwargs
        )
        if cached is not None:
            parsed = schema.model_validate_json(cached.text)
            cost = estimate_cost_usd(cached.model, cached.input_tokens, cached.output_tokens)
            elapsed = int((time.perf_counter() - started) * 1000)
            row = _log_call(
                db, run_id=run_id, agent_id=agent_id, provider=cached.provider,
                model=cached.model, risk_tier="low", input_tokens=cached.input_tokens,
                output_tokens=cached.output_tokens, cost_usd=cost, latency_ms=elapsed,
                replayed=True, status="ok",
            )
            return parsed, row

    providers = custom_providers or [
        build_provider(name, settings) for name in settings.fallback_provider_list
    ]
    errors: list[str] = []

    for provider in providers:
        model = "unknown"
        tier = "high" if risk_score >= 35.0 or complexity == "high" else "low"
        try:
            model, tier = select_model(
                provider, risk_score=risk_score, complexity=complexity, settings=settings
            )
            parsed, res = _call_with_backoff_and_guard(
                provider, prompt=prompt, system_prompt=system_prompt, model=model,
                schema=schema, backoff_base_s=backoff_base_s, max_rate_retries=max_rate_retries,
            )
            cost = estimate_cost_usd(res.model, res.input_tokens, res.output_tokens)
            elapsed = int((time.perf_counter() - started) * 1000)
            if record_fixture:
                kwargs = {"fixture_dir": fixture_dir} if fixture_dir else {}
                save_fixture(
                    agent_id=agent_id, prompt=prompt, schema_name=schema.__name__,
                    response=res, **kwargs,
                )
            logger.info("Gateway call succeeded via provider=%s model=%s", res.provider, res.model)
            row = _log_call(
                db, run_id=run_id, agent_id=agent_id, provider=res.provider, model=res.model,
                risk_tier=tier, input_tokens=res.input_tokens, output_tokens=res.output_tokens,
                cost_usd=cost, latency_ms=elapsed, replayed=False, status="ok",
            )
            return parsed, row
        except StructuredOutputError as err:
            elapsed = int((time.perf_counter() - started) * 1000)
            _log_call(
                db, run_id=run_id, agent_id=agent_id, provider=provider.name, model=model,
                risk_tier=tier, input_tokens=0, output_tokens=0, cost_usd=None,
                latency_ms=elapsed, replayed=False, status="validation_error",
                error_detail=str(err),
            )
            raise
        except Exception as exc:
            safe_exc = redact_secrets(
                str(exc),
                extra_secrets=(settings.gemini_api_key, settings.anthropic_api_key),
            )
            logger.warning("Provider %s unavailable: %s", provider.name, safe_exc)
            errors.append(f"{provider.name}: {safe_exc}")

    elapsed = int((time.perf_counter() - started) * 1000)
    summary = " | ".join(errors)
    row = _log_call(
        db, run_id=run_id, agent_id=agent_id, provider="none", model="none",
        risk_tier="high" if risk_score >= 35.0 else "low", input_tokens=0, output_tokens=0,
        cost_usd=None, latency_ms=elapsed, replayed=False, status="error", error_detail=summary,
    )
    raise ProviderUnavailableError(f"All AI providers unavailable: {row.error_detail}")
