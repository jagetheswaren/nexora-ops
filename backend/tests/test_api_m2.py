from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.database.connection import get_db
from app.main import app
from app.models import Base
from app.seed import seed_all


def _build_client(tmp_path: Path) -> TestClient:
    db_file = tmp_path / "m2_test.db"
    test_engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=test_engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    with TestingSession() as db:
        counts = seed_all(db)
        assert counts["runs"] == 30
        assert counts["shadow_decisions"] == 60
        assert counts["precedents"] == 15

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_m2_endpoints_and_trust_workflow(tmp_path: Path) -> None:
    client = _build_client(tmp_path)
    try:
        agents_res = client.get("/api/v1/agents")
        assert agents_res.status_code == 200
        assert len(agents_res.json()) == 6

        summary_res = client.get("/api/v1/company/summary")
        assert summary_res.status_code == 200
        summary = summary_res.json()
        assert summary["suppliers"] == 8
        assert summary["inventory_skus"] == 40
        assert summary["employees"] == 25

        inc_res = client.post(
            "/api/v1/incidents",
            json={
                "title": "Vendor C invoice mismatch",
                "category": "Finance",
                "source": "AP Inbox",
                "summary": "Invoice #992 differs from PO by $1,200.",
            },
        )
        assert inc_res.status_code == 201

        eval_support = client.post(
            "/api/v1/agents/support/trust-evaluate",
            json={"prediction_error": 2.0, "outcome_ok": True, "human_override": False},
        )
        assert eval_support.status_code == 200
        assert eval_support.json()["promotion_proposed"] is True

        eval_res = client.post(
            "/api/v1/agents/procurement/trust-evaluate",
            json={"prediction_error": 2.0, "outcome_ok": True, "human_override": False},
        )
        assert eval_res.status_code == 200
        assert eval_res.json()["promotion_proposed"] is True

        runs_res = client.get("/api/v1/runs")
        assert runs_res.status_code == 200
        assert len(runs_res.json()) == 30

        promote_res = client.post(
            "/api/v1/agents/procurement/promote",
            json={"confirmed_by": "ops-manager"},
        )
        assert promote_res.status_code == 200
        assert promote_res.json()["agent"]["autonomy_level"] == "L3"

        override_res = client.post(
            "/api/v1/agents/procurement/trust-evaluate",
            json={"prediction_error": 1.0, "outcome_ok": True, "human_override": True},
        )
        assert override_res.status_code == 200
        assert override_res.json()["agent"]["autonomy_level"] == "L2"

        run_res = client.get("/api/v1/runs/RUN-4521")
        assert run_res.status_code == 200
        assert run_res.json()["simulation"]["after_risk"] == 9.0

        int_res = client.get("/api/v1/integrations")
        assert int_res.status_code == 200
        assert all(item["status"] == "not_configured" for item in int_res.json())

        audit_res = client.get("/api/v1/audit-logs")
        assert audit_res.status_code == 200
        actions = [row["action"] for row in audit_res.json()]
        assert "trust.human_promotion" in actions
        assert "trust.auto_demotion" in actions
    finally:
        app.dependency_overrides.clear()
