from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings
from app.database.connection import get_db
from app.integrations.slack import send_slack_message
from app.main import app
from app.models import Base
from app.seed import seed_all
from evals.run_evals import run_all_evals


def test_five_eval_scenarios_pass() -> None:
    results = run_all_evals()
    assert len(results) == 5
    assert all(msg.startswith("PASS:") for _, msg in results)


def test_po_csv_export_and_slack_honest_modes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("SLACK_WEBHOOK_URL", "")
    monkeypatch.setenv("ADMIN_PASSWORD", "")
    get_settings.cache_clear()

    engine = create_engine(
        f"sqlite:///{tmp_path / 'slice4.db'}", connect_args={"check_same_thread": False}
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

        csv_res = client.get("/api/v1/orders/export.csv")
        assert csv_res.status_code == 200
        assert "text/csv" in csv_res.headers["content-type"]
        lines = csv_res.text.strip().splitlines()
        assert lines[0] == "id,sku,qty,supplier_id,status,eta_days,cost_usd"
        assert len(lines) == 13

        status_res = client.get("/api/v1/integrations/status")
        assert status_res.status_code == 200
        assert status_res.json()["slack"]["configured"] is False

        notify_unconf = client.post(
            "/api/v1/integrations/slack/notify",
            json={"title": "Test", "summary": "Unconfigured check"},
        )
        assert notify_unconf.status_code == 200
        assert notify_unconf.json()["status"] == "not_configured"
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()


def test_slack_send_with_mock_client_and_admin_password(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_client = MagicMock()
    fake_client.post.return_value.status_code = 200
    sent = send_slack_message(
        webhook_url="https://hooks.slack.com/services/T00/B00/XXX",
        title="Run Complete",
        summary="Split PO approved",
        run_id="RUN-4521",
        client=fake_client,
    )
    assert sent["status"] == "sent"
    fake_client.post.assert_called_once()

    monkeypatch.setenv("ADMIN_PASSWORD", "nexora-secret-pass")
    get_settings.cache_clear()
    try:
        with patch("app.api.routes.slice4.get_settings", return_value=get_settings()):
            client = TestClient(app)
            bad = client.post("/api/v1/auth/verify", json={"password": "wrong"})
            assert bad.status_code == 401
            ok = client.post("/api/v1/auth/verify", json={"password": "nexora-secret-pass"})
            assert ok.status_code == 200
            assert ok.json()["verified"] is True
    finally:
        get_settings.cache_clear()
