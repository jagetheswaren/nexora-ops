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
from app.seed import seed_all
from app.workflow.ticket_spike import execute_ticket_spike_run


class FakeTicketSpikeSequenceProvider:
    """Test-only stub provider for the 6 LLM steps in the ticket-spike workflow."""

    name = "gemini"

    def __init__(self) -> None:
        self._responses = [
            json.dumps(
                {
                    "goal": "Stabilize 3x ticket spike within 8h SLA and $2,500 L3 limit.",
                    "playbook_id": "PB-SUP-03",
                    "acting_agent_id": "support",
                    "assigned_agents": ["support", "hr-ops", "finance", "critic"],
                    "reasoning": "Ticket volume tripled; deploy FAQ auto-replies + standby shift.",
                    "confidence": 0.92,
                }
            ),
            json.dumps(
                {
                    "open_ticket_count": 42,
                    "urgent_ticket_count": 14,
                    "auto_reply_count": 28,
                    "escalate_count": 14,
                    "shift_hours_needed": 4.0,
                    "estimated_cost_usd": 480.0,
                    "cited_precedent_id": "PREC-04",
                    "reasoning": "28 L1 billing/shipping tickets match FAQ macros; 14 need staff.",
                    "confidence": 0.90,
                }
            ),
            json.dumps(
                {
                    "assigned_staff_count": 3,
                    "shift_hours": 4.0,
                    "overtime_cost_usd": 480.0,
                    "sla_recovery_hours": 3.5,
                    "reasoning": (
                        "3 Support standby agents x 4h at $40/hr = $480 within leave rules."
                    ),
                    "confidence": 0.91,
                }
            ),
            json.dumps(
                {
                    "verdict": "approve",
                    "department": "Support",
                    "remaining_budget_usd": 18000.0,
                    "proposed_cost_usd": 480.0,
                    "max_recommended_usd": 2000.0,
                    "reasoning": (
                        "$480 is 2.7% of remaining Support budget and below $2,500 L3 cap."
                    ),
                    "confidence": 0.94,
                }
            ),
            json.dumps(
                {
                    "objections": [],
                    "risk_score": 14.0,
                    "suggested_fix": "Cap standby at 3 agents for 4h and monitor queue hourly.",
                    "compromise_cost_usd": 480.0,
                    "compromise_expedite_qty": 3,
                    "compromise_standard_qty": 0,
                    "reasoning": "Low financial and SLA risk with 3 standby agents + macros.",
                    "confidence": 0.91,
                }
            ),
            json.dumps(
                {
                    "recommended_vendor_id": "SUP-02",
                    "recommended_vendor_name": "Support Standby Shift",
                    "expedite_qty": 3,
                    "standard_qty": 28,
                    "total_cost_usd": 480.0,
                    "unresolved_objections": 0,
                    "executive_summary": (
                        "Auto-replied 28 tickets + 3 standby staff for 4h ($480)."
                    ),
                    "reasoning": "Fits Support L3 authority and drops SLA breach risk cleanly.",
                    "confidence": 0.93,
                }
            ),
        ]

    def list_models(self) -> list[str]:
        return ["gemini-2.5-flash"]

    def generate(self, **kwargs: object) -> ProviderResponse:
        return ProviderResponse(
            text=self._responses.pop(0),
            input_tokens=160,
            output_tokens=65,
            provider=self.name,
            model=str(kwargs["model"]),
        )


def test_twin_what_if_endpoint_for_both_scenarios() -> None:
    client = TestClient(app)

    sup_low = client.post(
        "/api/v1/twin/what-if",
        json={"scenario": "supplier_delay", "delay_days": 9, "expedite_qty": 0},
    )
    sup_high = client.post(
        "/api/v1/twin/what-if",
        json={
            "scenario": "supplier_delay",
            "delay_days": 9,
            "expedite_qty": 160,
            "proposed_cost_usd": 4400.0,
        },
    )
    assert sup_low.status_code == 200 and sup_high.status_code == 200
    assert sup_high.json()["after_risk"] < sup_low.json()["before_risk"]

    tck = client.post(
        "/api/v1/twin/what-if",
        json={
            "scenario": "ticket_spike",
            "open_tickets": 42,
            "spike_multiplier": 3.0,
            "staff_assigned": 4,
            "shift_hours": 4.0,
            "overtime_cost_usd": 640.0,
        },
    )
    assert tck.status_code == 200
    assert tck.json()["after_risk"] < tck.json()["before_risk"]


def test_ticket_spike_pipeline_and_brief_export(tmp_path: Path) -> None:
    engine = create_engine(
        f"sqlite:///{tmp_path / 'slice3.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)

    with Session() as db:
        seed_all(db)
        inc = Incident(
            title="3x Support Ticket Spike",
            category="Support",
            source="Zendesk Queue Monitor",
            summary="Support ticket volume spiked 3x.",
            payload_json={"spike_multiplier": 3.0},
            status="open",
        )
        db.add(inc)
        db.flush()
        run = Run(incident_id=inc.id, status="queued", current_stage="intake")
        db.add(run)
        db.commit()
        db.refresh(run)
        run_id = run.id

        execute_ticket_spike_run(
            run_id, db_override=db, custom_providers=[FakeTicketSpikeSequenceProvider()]
        )

        refreshed = db.get(Run, run_id)
        assert refreshed is not None
        assert refreshed.status == "completed"
        assert db.scalar(select(Simulation).where(Simulation.run_id == run_id)) is not None
        gate = db.scalar(select(AuthorityDecision).where(AuthorityDecision.run_id == run_id))
        assert gate is not None and gate.verdict == "AUTO_EXECUTE"
        assert len(db.scalars(select(RunMessage).where(RunMessage.run_id == run_id)).all()) == 10
        assert len(db.scalars(select(LLMCall).where(LLMCall.run_id == run_id)).all()) == 6
        assert db.scalar(select(TrustEvent).where(TrustEvent.run_id == run_id)) is not None
        assert db.scalar(select(Precedent).where(Precedent.run_id == run_id)) is not None

    def override_db():
        with Session() as db:
            yield db

    app.dependency_overrides[get_db] = override_db
    try:
        client = TestClient(app)
        brief_res = client.get(f"/api/v1/runs/{run_id}/brief")
        assert brief_res.status_code == 200
        md = brief_res.json()["markdown"]
        assert f"# Executive Brief — {run_id}" in md
        assert "AUTO_EXECUTE" in md

        with patch("app.api.routes.slice3.execute_ticket_spike_run") as bg_mock:
            start_res = client.post(
                "/api/v1/scenarios/ticket-spike/start",
                json={"spike_multiplier": 3.0},
            )
            assert start_res.status_code == 200
            assert start_res.json()["status"] == "queued"
            bg_mock.assert_called_once_with(start_res.json()["run_id"])
    finally:
        app.dependency_overrides.clear()
