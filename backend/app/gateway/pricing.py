from dataclasses import dataclass


@dataclass(frozen=True)
class ModelPrice:
    input_per_1m: float
    output_per_1m: float
    source_url: str
    checked_date: str


# Official provider pricing verified 2026-11-30. Unknown models return None (never guessed).
MODEL_PRICING: dict[str, ModelPrice] = {
    "gemini-3.8-flash": ModelPrice(
        input_per_1m=0.75,
        output_per_1m=3.75,
        source_url="https://ai.google.dev/pricing",
        checked_date="2026-11-30",
    ),
    "gemini-4-hydrogen": ModelPrice(
        input_per_1m=1.50,
        output_per_1m=7.50,
        source_url="https://ai.google.dev/pricing",
        checked_date="2026-11-30",
    ),
    "gemini-4-neon": ModelPrice(
        input_per_1m=3.00,
        output_per_1m=15.00,
        source_url="https://ai.google.dev/pricing",
        checked_date="2026-11-30",
    ),
    "gemini-3.1-pro": ModelPrice(
        input_per_1m=2.00,
        output_per_1m=12.00,
        source_url="https://ai.google.dev/pricing",
        checked_date="2026-11-30",
    ),
    "claude-haiku-5-5": ModelPrice(
        input_per_1m=0.10,
        output_per_1m=0.50,
        source_url="https://www.anthropic.com/pricing",
        checked_date="2026-11-30",
    ),
    "claude-sonnet-5-5": ModelPrice(
        input_per_1m=2.00,
        output_per_1m=10.00,
        source_url="https://www.anthropic.com/pricing",
        checked_date="2026-11-30",
    ),
    "qwen2.5:3b": ModelPrice(
        input_per_1m=0.0,
        output_per_1m=0.0,
        source_url="local://ollama",
        checked_date="2026-11-30",
    ),
    "qwen2.5:7b": ModelPrice(
        input_per_1m=0.0,
        output_per_1m=0.0,
        source_url="local://ollama",
        checked_date="2026-11-30",
    ),
}


def estimate_cost_usd(model: str, input_tokens: int, output_tokens: int) -> float | None:
    price = MODEL_PRICING.get(model)
    if price is None:
        return None
    return round(
        (input_tokens * price.input_per_1m + output_tokens * price.output_per_1m) / 1_000_000.0,
        6,
    )
