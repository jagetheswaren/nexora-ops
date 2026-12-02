from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.core.security import rate_limiter
from app.database.connection import get_db
from app.main import app
from app.models import Base
from app.seed import seed_all


def test_security_headers_and_company_overview(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ADMIN_PASSWORD", "")
    get_settings.cache_clear()
    rate_limiter.reset()

    engine = create_engine(
        f"sqlite:///{tmp_path / 'sec.db'}", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    with Session() as db:
        seed_all(db)

    def override_db():
        with Session() as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    try:
        client = TestClient(app)
        res = client.get("/api/v1/company/overview")
        assert res.status_code == 200
        assert res.headers["X-Content-Type-Options"] == "nosniff"
        assert res.headers["X-Frame-Options"] == "DENY"
        body = res.json()
        assert len(body["budgets"]) == 5
        assert len(body["suppliers"]) == 8
        assert len(body["recent_orders"]) == 6

        auth_res = client.get("/api/v1/integrations/status")
        assert auth_res.status_code == 200
        assert "no-store" in auth_res.headers.get("Cache-Control", "")
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()
        rate_limiter.reset()


def test_admin_guard_enforced_across_mutating_routes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ADMIN_PASSWORD", "launch-guard-99")
    get_settings.cache_clear()
    rate_limiter.reset()

    engine = create_engine(
        f"sqlite:///{tmp_path / 'guard.db'}", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    with Session() as db:
        seed_all(db)

    def override_db():
        with Session() as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    try:
        client = TestClient(app)
        for path, payload in [
            ("/api/v1/scenarios/supplier-delay/start", {}),
            ("/api/v1/scenarios/ticket-spike/start", {}),
            ("/api/v1/runs/RUN-4521/approve", {"decided_by": "ops"}),
            ("/api/v1/agents/support/promote", {"confirmed_by": "ops"}),
            ("/api/v1/integrations/slack/notify", {"title": "Hi", "summary": "Test"}),
        ]:
            denied = client.post(path, json=payload)
            assert denied.status_code == 401

        with patch("app.api.routes.slice1.execute_supplier_delay_run"):
            allowed = client.post(
                "/api/v1/scenarios/supplier-delay/start",
                json={},
                headers={"X-Admin-Password": "launch-guard-99"},
            )
            assert allowed.status_code == 200
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()
        rate_limiter.reset()


def test_rate_limiter_triggers_429() -> None:
    rate_limiter.reset()
    rate_limiter.max_requests = 3
    try:
        client = TestClient(app)
        for _ in range(3):
            ok = client.post("/api/v1/auth/verify", json={"password": ""})
            assert ok.status_code in (200, 401)
        blocked = client.post("/api/v1/auth/verify", json={"password": ""})
        assert blocked.status_code == 429
        assert "Retry-After" in blocked.headers
    finally:
        rate_limiter.max_requests = 30
        rate_limiter.reset()
