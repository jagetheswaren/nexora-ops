from dataclasses import dataclass
from typing import Protocol

from pydantic import BaseModel

from app.core.config import Settings


class ProviderUnavailableError(RuntimeError):
    """Raised when a provider has no credentials or fails at transport/API layer."""


@dataclass(frozen=True)
class ProviderResponse:
    text: str
    input_tokens: int
    output_tokens: int
    provider: str
    model: str


class LLMProvider(Protocol):
    name: str

    def generate(
        self,
        *,
        prompt: str,
        system_prompt: str,
        model: str,
        schema: type[BaseModel],
    ) -> ProviderResponse: ...


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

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
        usage = getattr(response, "usage_metadata", None)
        in_tok = int(getattr(usage, "prompt_token_count", 0) or 0)
        out_tok = int(getattr(usage, "candidates_token_count", 0) or 0)
        return ProviderResponse(
            text=response.text or "{}",
            input_tokens=in_tok,
            output_tokens=out_tok,
            provider=self.name,
            model=model,
        )


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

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
        schema_hint = schema.model_json_schema()
        full_system = f"{system_prompt}\nReturn valid JSON matching schema: {schema_hint}"
        msg = client.messages.create(
            model=model,
            max_tokens=1024,
            system=full_system,
            messages=[{"role": "user", "content": prompt}],
        )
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
            client = Client(host=self.base_url)
            res = client.chat(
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
