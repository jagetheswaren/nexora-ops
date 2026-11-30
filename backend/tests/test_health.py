from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_endpoint_returns_ok() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "NEXORA OPS"
    assert body["database_connected"] is True
    assert body["database"] in {"sqlite", "sqlite_fallback", "postgresql"}
    assert body["ai_provider"] in {"gemini", "anthropic", "ollama", "demo"}


def test_openapi_docs_accessible() -> None:
    response = client.get("/docs")
    assert response.status_code == 200


def test_sqlite_fallback_on_unreachable_primary() -> None:
    from app.database.connection import init_engine

    engine, backend_name = init_engine(
        primary_url="postgresql+psycopg://invalid:invalid@127.0.0.1:59999/none",
        fallback_url="sqlite:///:memory:",
    )
    assert backend_name == "sqlite_fallback"
    engine.dispose()
