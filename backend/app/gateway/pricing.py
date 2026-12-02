from dataclasses import dataclass


@dataclass(frozen=True)
class ModelPrice:
    input_per_1m: float
    output_per_1m: float
    source_url: str
    checked_date: str


# Only prices directly observed (local Ollama = $0) are populated.
# Cloud model prices return None (stored as SQL NULL) until verified from live/official docs.
MODEL_PRICING: dict[str, ModelPrice] = {
    "qwen2.5:0.5b": ModelPrice(
        input_per_1m=0.0,
        output_per_1m=0.0,
        source_url="local://ollama",
        checked_date="2026-12-02",
    ),
    "qwen2.5:1.5b": ModelPrice(
        input_per_1m=0.0,
        output_per_1m=0.0,
        source_url="local://ollama",
        checked_date="2026-12-02",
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
