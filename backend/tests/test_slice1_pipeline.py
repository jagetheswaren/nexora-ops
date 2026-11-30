import json
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.database.connection import get_db
from app.gateway.providers import ProviderResponse
from app.main import app
from app.models import (
    Agent,
    AuditLog,
    AuthorityDecision,
    Base,
    Incident,
    LLMCall,
    Precedent,
    Run,
    RunMessage,
    Simulation,
    TrustEvent,
)
from app.policy.gate import evaluate_authority_gate
from app.seed import seed_all
from app.twin.simulator import simulate_supplier_delay
from app.workflow.runner import execute_supplier_delay_run


class FakeSlice1SequenceProvider:
    """Test-only stub provider supplying valid structured JSON for the 5 Slice 1 LLM steps."""

    name = "gemini"

    def __init__(self) -> None:
        self._responses = [
            json.dumps(
                {
                    "goal": "Prevent SKU-210 stockout within Operations budget.",
                    "playbook_id": "PB-SUPPLY-01",
                    "acting_agent_id": "procurement",
                    "assigned_agents": ["procurement", "finance", "critic"],
                    "reasoning": "Delay exceeds 6-day runway; evaluate expedited split PO.",
                    "confidence": 0.91,
                }
            ),
            json.dumps(
                {
                    "vendor_id": "SUP-02",
                    "vendor_name": "Backup Vendor B",
                    "expedite_qty": 200,
                    "standard_qty": 0,
                    "estimated_cost_usd": 7000.0,
                    "lead_time_days": 5.0,
                    "cited_precedent_id": "PREC-01",
                    "reasoning": "Full expedite via Backup Vendor B covers 9-day primary delay.",
                    "confidence": 0.87,
                }
            ),
            json.dumps(
                {
                    "verdict": "object",
                    "department": "Operations",
                    "remaining_budget_usd": 14400.0,
                    "proposed_cost_usd": 7000.0,
                    "max_recommended_usd": 4500.0,
                    "reasoning": "7000 USD consumes 49% of remaining Operations budget.",
                    "confidence": 0.89,
                }
            ),
            json.dumps(
                {
                    "objections": ["Full 200-unit expedite exceeds Finance 4500 USD cap."],
                    "risk_score": 21.0,
                    "suggested_fix": "Split 120 expedite + 80 standard with Backup Vendor B.",
                    "compromise_cost_usd": 4400.0,
                    "compromise_expedite_qty": 120,
                    "compromise_standard_qty": 80,
                    "reasoning": "120 expedite units hold stock above 0 while primary recovers.",
                    "confidence": 0.90,
                }
            ),
            json.dumps(
                {
                    "recommended_vendor_id": "SUP-02",
                    "recommended_vendor_name": "Backup Vendor B",
                    "expedite_qty": 120,
                    "standard_qty": 80,
                    "total_cost_usd": 4400.0,
                    "unresolved_objections": 0,
                    "executive_summary": (
                        "Split PO: 120 expedite + 80 standard via SUP-02 ($4,400)."
                    ),
                    "reasoning": "Finance cap satisfied and stockout risk sharply reduced.",
                    "confidence": 0.92,
                }
            ),
        ]

    def list_models(self) -> list[str]:
        return ["gemini-2.5-flash"]

    def generate(self, **kwargs: object) -> ProviderResponse:
        return ProviderResponse(
            text=self._responses.pop(0),
            input_tokens=180,
            output_tokens=75,
            provider=self.name,
            model=str(kwargs["model"]),
        )


def test_twin_simulator_and_authority_gate_rules() -> None:
    twin = simulate_supplier_delay(
        on_hand=150,
        avg_daily_demand=25.0,
        unit_cost=32.0,
        primary_lead_mean=5.0,
        primary_lead_sd=1.8,
        primary_reliability=0.84,
        delay_days=9.0,
        backup_lead_mean=6.0,
        backup_lead_sd=0.8,
        backup_reliability=0.96,
        expedite_qty=120,
        proposed_cost_usd=4400.0,
        remaining_budget_usd=14400.0,
    )
    assert twin.before_risk > twin.after_risk
    assert twin.days_of_stock_after > twin.days_of_stock_before
    assert twin.stockout_before_pct > twin.stockout_after_pct

    l2_gate = evaluate_authority_gate(
        agent_name="Procurement",
        agent_level="L2",
        spend_limit_usd=5000.0,
        risk_limit=35.0,
        proposed_cost_usd=4400.0,
        after_risk=twin.after_risk,
        remaining_budget_usd=14400.0,
    )
    assert l2_gate.verdict == "REQUIRE_APPROVAL"

    l3_auto = evaluate_authority_gate(
        agent_name="Procurement",
        agent_level="L3",
        spend_limit_usd=5000.0,
        risk_limit=35.0,
        proposed_cost_usd=4400.0,
        after_risk=22.0,
        remaining_budget_usd=14400.0,
    )
    assert l3_auto.verdict == "AUTO_EXECUTE"

    blocked = evaluate_authority_gate(
        agent_name="Procurement",
        agent_level="L3",
        spend_limit_usd=20000.0,
        risk_limit=35.0,
        proposed_cost_usd=18000.0,
        after_risk=22.0,
        remaining_budget_usd=14400.0,
    )
    assert blocked.verdict == "BLOCKED"


def test_slice1_pipeline_and_approval_flow(tmp_path: Path) -> None:
    engine = create_engine(
        f"sqlite:///{tmp_path / 'slice1.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)

    with Session() as db:
        seed_all(db)
        inc = Incident(
            title="Supplier A delay 9d",
            category="Supply Chain",
            source="ERP Webhook",
            summary="SKU-210 has 6 days of stock; primary delayed 9 days.",
            payload_json={"sku": "SKU-210", "delay_days": 9},
            status="open",
        )
        db.add(inc)
        db.flush()
        run = Run(incident_id=inc.id, status="queued", current_stage="intake")
        db.add(run)
        db.commit()
        db.refresh(run)
        run_id = run.id

        execute_supplier_delay_run(
            run_id, db_override=db, custom_providers=[FakeSlice1SequenceProvider()]
        )

        refreshed = db.get(Run, run_id)
        assert refreshed is not None
        assert refreshed.status == "waiting_approval"
        assert db.scalar(select(Simulation).where(Simulation.run_id == run_id)) is not None
        assert db.scalar(select(AuthorityDecision).where(AuthorityDecision.run_id == run_id))
        msgs = db.scalars(select(RunMessage).where(RunMessage.run_id == run_id)).all()
        assert len(msgs) == 8
        llm_rows = db.scalars(select(LLMCall).where(LLMCall.run_id == run_id)).all()
        assert len(llm_rows) == 5
        assert all(row.cost_usd is None for row in llm_rows)

    def override_db():
        with Session() as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    try:
        client = TestClient(app)
        res = client.post(
            f"/api/v1/runs/{run_id}/approve",
            json={"decided_by": "ops.manager", "notes": "Split PO approved"},
        )
        assert res.status_code == 200
        assert res.json()["status"] == "completed"

        with Session() as db:
            proc = db.get(Agent, "procurement")
            assert proc is not None
            assert proc.runs_total == 20
            assert db.scalar(select(TrustEvent).where(TrustEvent.run_id == run_id)) is not None
            assert db.scalar(select(Precedent).where(Precedent.run_id == run_id)) is not None
            actions = set(db.scalars(select(AuditLog.action)).all())
            assert "run.completed" in actions
            assert "trust.promotion_proposed" in actions
    finally:
        app.dependency_overrides.clear()


def test_slice1_start_endpoint_and_websockets(tmp_path: Path) -> None:
    engine = create_engine(
        f"sqlite:///{tmp_path / 'slice1_ws.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)

    def override_db():
        with Session() as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    try:
        client = TestClient(app)
        with patch("app.api.routes.slice1.execute_supplier_delay_run") as bg_mock:
            res = client.post(
                "/api/v1/scenarios/supplier-delay/start",
                json={"sku": "SKU-210", "delay_days": 9},
            )
            assert res.status_code == 200
            payload = res.json()
            assert payload["status"] == "queued"
            bg_mock.assert_called_once_with(payload["run_id"])

        with client.websocket_connect("/ws/live"):
            pass
        with client.websocket_connect(f"/ws/runs/{payload['run_id']}"):
            pass
    finally:
        app.dependency_overrides.clear()
