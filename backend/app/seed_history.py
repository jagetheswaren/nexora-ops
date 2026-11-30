from sqlalchemy.orm import Session

from app.models import (
    AuthorityDecision,
    Incident,
    Precedent,
    Run,
    RunMessage,
    ShadowDecision,
    Simulation,
)


def seed_history(db: Session) -> None:
    categories = ("Supply Chain", "Customer Ops", "Finance Governance", "HR / Ops")
    acting_agents = ("procurement", "support", "finance", "hr-ops")
    playbooks = ("PB-SUPPLY-01", "PB-SUP-03", "PB-FIN-02", "PB-SUP-03")
    sources = ("ERP Webhook", "Gmail Support", "Google Sheets FP&A", "Slack Ops")

    for idx in range(1, 31):
        run_num = 4500 + idx
        run_id = f"RUN-{run_num}"
        inc_id = f"INC-{run_num}"
        cat = categories[(idx - 1) % len(categories)]
        agent_id = acting_agents[(idx - 1) % len(acting_agents)]
        is_primary = run_id == "RUN-4521"

        before_risk = 64.0 if is_primary else float(42 + (idx * 7) % 38)
        after_risk = 9.0 if is_primary else float(8 + (idx * 3) % 16)
        cost_usd = 6400.0 if is_primary else float(1200 + (idx * 350) % 9500)
        verdict = "REQUIRE_APPROVAL" if (is_primary or cost_usd > 5000) else "AUTO_EXECUTE"
        status = "waiting_approval" if is_primary else "completed"

        db.add(Incident(
            id=inc_id,
            title="Supplier A delay 9d" if is_primary else f"{cat} Incident #{run_num}",
            category=cat,
            source=sources[(idx - 1) % len(sources)],
            summary=(
                "SKU-210 has 6 days of stock; primary shipment #4521 delayed 9 days."
                if is_primary
                else f"Operational event #{run_num} requiring multi-agent triage in {cat}."
            ),
            payload_json={"sku": f"SKU-{200 + idx}", "severity": "high" if idx % 3 == 0 else "med"},
            status="waiting_approval" if is_primary else "resolved",
        ))
        db.add(Run(
            id=run_id,
            incident_id=inc_id,
            playbook_id=playbooks[(idx - 1) % len(playbooks)],
            status=status,
            current_stage="authority_gate" if is_primary else "executive_brief",
            brief_headline=(
                "Split PO prevents SKU-210 stockout at +4.0% net cost delta."
                if is_primary
                else f"Resolved {cat} incident #{run_num} within SLA target."
            ),
            outcome_summary=(
                "Pending manager approval on split purchase order ($6,400)."
                if is_primary
                else f"Executed via {agent_id}; actual risk matched Twin forecast."
            ),
        ))
        db.add(Simulation(
            run_id=run_id,
            before_risk=before_risk,
            after_risk=after_risk,
            cost_usd=cost_usd,
            cost_delta_pct=4.0 if is_primary else round(((idx % 9) - 2) * 1.1, 1),
            days_of_stock_before=6.0 if is_primary else float(5 + idx % 10),
            days_of_stock_after=21.0 if is_primary else float(15 + idx % 12),
            stockout_before_pct=before_risk,
            stockout_after_pct=after_risk,
            confidence=0.91 if is_primary else round(0.84 + (idx % 12) * 0.01, 2),
            actual_risk=None if is_primary else after_risk + (1.0 if idx % 5 == 0 else 0.0),
        ))
        db.add(AuthorityDecision(
            run_id=run_id,
            acting_agent_id=agent_id,
            agent_level="L2" if agent_id in ("procurement", "hr-ops") else "L3",
            spend_limit_usd=5000.0 if agent_id == "procurement" else 10000.0,
            proposed_cost_usd=cost_usd,
            verdict=verdict,
            reason=(
                "Procurement is L2 (Act with approval) and $6,400 exceeds $5,000 limit."
                if is_primary
                else f"Evaluated {agent_id} limits against ${cost_usd:,.0f} proposed cost."
            ),
            decided_by=None if is_primary else "ops-manager",
        ))
        db.add(RunMessage(
            run_id=run_id,
            step_index=0,
            stage_label="Intake",
            from_node_id="intake",
            to_node_id="orchestrator",
            edge_id="e-intake-orch",
            actor_name="Intake",
            message_type="intake",
            content=f"Ingested incident #{run_num} from {sources[(idx - 1) % len(sources)]}.",
            confidence=1.0,
        ))

    for i in range(1, 16):
        cat = categories[(i - 1) % len(categories)]
        db.add(Precedent(
            run_id=f"RUN-{4500 + i}",
            category=cat,
            situation=f"Recurring {cat} disruption pattern #{i} with elevated SLA risk.",
            options_json=["Standard remediation", "Split expedited intervention"],
            decision=f"Applied balanced mitigation option #{i} under budget cap.",
            outcome=f"Stabilized risk score with {round(1.2 + (i % 5) * 0.8, 1)}% cost delta.",
            cost_delta_pct=round(1.2 + (i % 5) * 0.8, 1),
        ))

    for i in range(1, 61):
        agent_id = acting_agents[(i - 1) % len(acting_agents)]
        agreed = (i % 9) != 0
        db.add(ShadowDecision(
            agent_id=agent_id,
            incident_id=f"INC-{4501 + ((i - 1) % 30)}",
            agent_choice=f"Proposed action #{i} by {agent_id}",
            human_choice=(
                f"Proposed action #{i} by {agent_id}" if agreed else f"Manual override #{i}"
            ),
            agreed=agreed,
            notes="Aligned with operator decision." if agreed else "Operator adjusted vendor.",
        ))
