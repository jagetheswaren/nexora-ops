from dataclasses import dataclass
from typing import Protocol

from pydantic import BaseModel

from app.core.config import Settings


class ProviderUnavailableError(RuntimeError):
    """Raised when a provider has no credentials or fails at transport/API layer."""


class RateLimitError(ProviderUnavailableError):
    """Raised when an upstream provider signals HTTP 429 or quota exhaustion."""


@dataclass(frozen=True)
class ProviderResponse:
    text: str
    input_tokens: int
    output_tokens: int
    provider: str
    model: str


class LLMProvider(Protocol):
    name: str

    def list_models(self) -> list[str]: ...

    def generate(
        self,
        *,
        prompt: str,
        system_prompt: str,
        model: str,
        schema: type[BaseModel],
    ) -> ProviderResponse: ...


def _is_rate_limit(exc: Exception) -> bool:
    msg = str(exc).lower()
    return "429" in msg or "rate limit" in msg or "resource_exhausted" in msg or "quota" in msg


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key
        self._cached_models: list[str] | None = None

    def list_models(self) -> list[str]:
        if not self.api_key:
            raise ProviderUnavailableError("GEMINI_API_KEY is not configured in backend/.env.")
        if self._cached_models is not None:
            return self._cached_models

        from google import genai

        client = genai.Client(api_key=self.api_key)
        names: list[str] = []
        for m in client.models.list():
            raw = getattr(m, "name", "") or ""
            short = raw.removeprefix("models/")
            methods = getattr(m, "supported_actions", None) or getattr(
                m, "supported_generation_methods", None
            ) or []
            if short.startswith("gemini") and (not methods or "generateContent" in methods):
                names.append(short)
        self._cached_models = names
        return names

    def generate(
        self,
        *,
        prompt: str,
        system_prompt: str,
        model: str,
        schema: type[BaseModel],
    ) -> ProviderResponse:
        if not self.api_key:
            raise ProviderUnavailableError("GEMINI_API_KEY is not configured in backend/.env.")
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=self.api_key)
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    response_schema=schema,
                    temperature=0.1,
                ),
            )
        except Exception as exc:
            if _is_rate_limit(exc):
                raise RateLimitError(f"Gemini rate limited: {exc}") from exc
            raise ProviderUnavailableError(f"Gemini request failed: {exc}") from exc

        usage = getattr(response, "usage_metadata", None)
        return ProviderResponse(
            text=response.text or "{}",
            input_tokens=int(getattr(usage, "prompt_token_count", 0) or 0),
            output_tokens=int(getattr(usage, "candidates_token_count", 0) or 0),
            provider=self.name,
            model=model,
        )


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key
        self._cached_models: list[str] | None = None

    def list_models(self) -> list[str]:
        if not self.api_key:
            raise ProviderUnavailableError("ANTHROPIC_API_KEY is not configured in backend/.env.")
        if self._cached_models is not None:
            return self._cached_models

        from anthropic import Anthropic

        client = Anthropic(api_key=self.api_key)
        page = client.models.list()
        self._cached_models = [m.id for m in page.data]
        return self._cached_models

    def generate(
        self,
        *,
        prompt: str,
        system_prompt: str,
        model: str,
        schema: type[BaseModel],
    ) -> ProviderResponse:
        if not self.api_key:
            raise ProviderUnavailableError("ANTHROPIC_API_KEY is not configured in backend/.env.")
        from anthropic import Anthropic

        client = Anthropic(api_key=self.api_key)
        full_system = (
            f"{system_prompt}\nReturn valid JSON matching schema: {schema.model_json_schema()}"
        )
        try:
            msg = client.messages.create(
                model=model,
                max_tokens=1024,
                system=full_system,
                messages=[{"role": "user", "content": prompt}],
            )
        except Exception as exc:
            if _is_rate_limit(exc):
                raise RateLimitError(f"Anthropic rate limited: {exc}") from exc
            raise ProviderUnavailableError(f"Anthropic request failed: {exc}") from exc

        text = "".join(
            block.text for block in msg.content if getattr(block, "type", "") == "text"
        )
        return ProviderResponse(
            text=text,
            input_tokens=int(msg.usage.input_tokens),
            output_tokens=int(msg.usage.output_tokens),
            provider=self.name,
            model=model,
        )


class OllamaProvider:
    name = "ollama"

    def __init__(self, base_url: str) -> None:
        self.base_url = base_url

    def list_models(self) -> list[str]:
        from ollama import Client

        try:
            res = Client(host=self.base_url).list()
            models = res.get("models", []) if isinstance(res, dict) else getattr(res, "models", [])
            names: list[str] = []
            for item in models:
                name = item.get("model") if isinstance(item, dict) else getattr(item, "model", "")
                if name:
                    names.append(str(name))
            return names
        except Exception as exc:
            raise ProviderUnavailableError(f"Ollama unreachable at {self.base_url}: {exc}") from exc

    def generate(
        self,
        *,
        prompt: str,
        system_prompt: str,
        model: str,
        schema: type[BaseModel],
    ) -> ProviderResponse:
        from ollama import Client

        try:
            res = Client(host=self.base_url).chat(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
                format=schema.model_json_schema(),
                options={"temperature": 0.1},
            )
        except Exception as exc:
            raise ProviderUnavailableError(f"Ollama unreachable at {self.base_url}: {exc}") from exc

        return ProviderResponse(
            text=res["message"]["content"],
            input_tokens=int(res.get("prompt_eval_count", 0) or 0),
            output_tokens=int(res.get("eval_count", 0) or 0),
            provider=self.name,
            model=model,
        )


def build_provider(name: str, settings: Settings) -> LLMProvider:
    key = name.lower().strip()
    if key == "gemini":
        return GeminiProvider(settings.gemini_api_key)
    if key == "anthropic":
        return AnthropicProvider(settings.anthropic_api_key)
    if key == "ollama":
        return OllamaProvider(settings.ollama_base_url)
    raise ProviderUnavailableError(f"Unsupported provider '{name}'.")
