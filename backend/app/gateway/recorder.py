import hashlib
import json
from pathlib import Path

from app.gateway.providers import ProviderResponse

DEFAULT_FIXTURE_DIR = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "llm"


def fixture_key(*, agent_id: str, prompt: str, schema_name: str) -> str:
    digest = hashlib.sha256(f"{agent_id}|{schema_name}|{prompt}".encode()).hexdigest()[:16]
    return f"{agent_id}_{schema_name}_{digest}.json"


def save_fixture(
    *,
    agent_id: str,
    prompt: str,
    schema_name: str,
    response: ProviderResponse,
    fixture_dir: Path = DEFAULT_FIXTURE_DIR,
) -> Path:
    fixture_dir.mkdir(parents=True, exist_ok=True)
    target = fixture_dir / fixture_key(agent_id=agent_id, prompt=prompt, schema_name=schema_name)
    payload = {
        "agent_id": agent_id,
        "schema": schema_name,
        "provider": response.provider,
        "model": response.model,
        "input_tokens": response.input_tokens,
        "output_tokens": response.output_tokens,
        "text": response.text,
    }
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return target


def load_fixture(
    *,
    agent_id: str,
    prompt: str,
    schema_name: str,
    fixture_dir: Path = DEFAULT_FIXTURE_DIR,
) -> ProviderResponse | None:
    target = fixture_dir / fixture_key(agent_id=agent_id, prompt=prompt, schema_name=schema_name)
    if not target.exists():
        return None
    data = json.loads(target.read_text(encoding="utf-8"))
    return ProviderResponse(
        text=data["text"],
        input_tokens=int(data["input_tokens"]),
        output_tokens=int(data["output_tokens"]),
        provider=f"fixture:{data['provider']}",
        model=data["model"],
    )
