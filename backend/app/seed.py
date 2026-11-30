from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.connection import SessionLocal, engine
from app.models import (
    Agent,
    AuditLog,
    AuthorityDecision,
    Base,
    Budget,
    Employee,
    Incident,
    Integration,
    InventoryItem,
    Playbook,
    Policy,
    Precedent,
    PurchaseOrder,
    Run,
    RunMessage,
    ShadowDecision,
    Simulation,
    Supplier,
    Ticket,
)
from app.seed_data import AGENTS_SEED, BUDGETS_SEED, POLICIES_SEED, SUPPLIERS_SEED


def _seed_company(db: Session) -> None:
    db.add_all([Supplier(
        id=s.id, name=s.name, lead_time_mean=s.lead_time_mean,
        lead_time_sd=s.lead_time_sd, reliability=s.reliability, price_index=s.price_index,
    ) for s in SUPPLIERS_SEED])
    db.add_all([Budget(
        id=b.id, department=b.department, total_usd=b.total_usd, spent_usd=b.spent_usd,
    ) for b in BUDGETS_SEED])

    for i in range(1, 41):
        sku = f"SKU-{200 + i}"
        is_critical = sku == "SKU-210"
        on_hand = 150 if is_critical else 180 + (i * 17) % 420
        demand = 25.0 if is_critical else float(8 + (i * 3) % 24)
        db.add(InventoryItem(
            sku=sku,
            name="Precision Servo Assembly" if is_critical else f"Enterprise Component {i:02d}",
            on_hand=on_hand,
            reorder_point=200 if is_critical else 120,
            avg_daily_demand=demand,
            unit_cost=32.0 if is_critical else round(14.0 + (i % 15) * 4.5, 2),
            supplier_id=f"SUP-0{((i - 1) % 8) + 1}",
        ))

    for i in range(1, 13):
        db.add(PurchaseOrder(
            sku=f"SKU-{200 + i}",
            qty=100 + i * 25,
            supplier_id=f"SUP-0{((i - 1) % 8) + 1}",
            status="delayed" if i == 1 else "open",
            eta_days=9 if i == 1 else 3 + (i % 6),
            cost_usd=round(1800.0 + i * 420.0, 2),
        ))

    priorities = ("P0", "P1", "P2")
    sentiments = ("negative", "neutral", "positive")
    for i in range(1, 61):
        db.add(Ticket(
            subject=f"Order & Billing Inquiry #{1000 + i}",
            body=f"Customer reported invoice mismatch or delivery delay on ref #{4500 + i}.",
            priority=priorities[i % 3],
            status="open" if i <= 25 else "resolved",
            sentiment=sentiments[i % 3],
            sla_hours=4 if i % 3 == 0 else 24,
        ))

    roles = ("Buyer", "Support Specialist", "Ops Coordinator", "Financial Analyst", "Shift Lead")
    depts = ("Operations", "Support", "Procurement", "Finance", "HR")
    shifts = ("Day", "Swing", "Night")
    for i in range(1, 26):
        db.add(Employee(
            name=f"Employee {i:02d}",
            role=roles[i % len(roles)],
            department=depts[i % len(depts)],
            shift=shifts[i % len(shifts)],
            leave_balance=8 + (i % 12),
        ))


def _seed_operations(db: Session) -> None:
    for a in AGENTS_SEED:
        db.add(Agent(
            id=a.id, name=a.name, role=a.role, autonomy_level=a.autonomy_level,
            autonomy_label=a.autonomy_label, spend_limit_usd=a.spend_limit_usd,
            risk_limit=a.risk_limit, trust_score=a.trust_score, runs_total=a.runs_total,
            approved_runs=a.approved_runs, summary=a.summary,
        ))
    for p in POLICIES_SEED:
        db.add(Policy(id=p.id, name=p.name, rule_json=p.rule_json, is_active=True))

    db.add_all([
        Playbook(
            id="PB-SUPPLY-01",
            name="Supplier Delay Mitigation",
            trigger_pattern="supplier delay shipment late stockout",
            steps_json=["procurement", "finance", "critic", "twin", "gate"],
        ),
        Playbook(
            id="PB-SUP-03",
            name="Support Ticket Spike Triage",
            trigger_pattern="ticket spike complaints sla",
            steps_json=["support", "hr-ops", "critic", "twin", "gate"],
        ),
        Playbook(
            id="PB-FIN-02",
            name="Budget Cap Reallocation",
            trigger_pattern="budget cut spend cap",
            steps_json=["finance", "procurement", "critic", "twin", "gate"],
        ),
    ])

    for provider in ("slack", "google_sheets", "gmail"):
        db.add(Integration(provider=provider, status="not_configured", config_json={}))

    inc = Incident(
        id="INC-4521",
        title="Supplier A delay 9d",
        category="Supply Chain",
        source="ERP Inventory Webhook",
        summary="SKU-210 has 6 days of stock; primary shipment #4521 delayed 9 days.",
        payload_json={"sku": "SKU-210", "delay_days": 9, "on_hand": 150},
        status="waiting_approval",
    )
    db.add(inc)
    run = Run(
        id="RUN-4521",
        incident_id="INC-4521",
        playbook_id="PB-SUPPLY-01",
        status="waiting_approval",
        current_stage="authority_gate",
        brief_headline="Split PO prevents SKU-210 stockout at +4.0% net cost delta.",
        outcome_summary="Pending manager approval on split purchase order ($6,400).",
    )
    db.add(run)
    db.add(Simulation(
        run_id="RUN-4521", before_risk=64.0, after_risk=9.0, cost_usd=6400.0,
        cost_delta_pct=4.0, days_of_stock_before=6.0, days_of_stock_after=21.0,
        stockout_before_pct=64.0, stockout_after_pct=9.0, confidence=0.91,
    ))
    db.add(AuthorityDecision(
        run_id="RUN-4521", acting_agent_id="procurement", agent_level="L2",
        spend_limit_usd=5000.0, proposed_cost_usd=6400.0, verdict="REQUIRE_APPROVAL",
        reason="Procurement is L2 (Act with approval) and $6,400 exceeds $5,000 limit.",
    ))
    db.add(RunMessage(
        run_id="RUN-4521", step_index=0, stage_label="Intake",
        from_node_id="intake", to_node_id="orchestrator", edge_id="e-intake-orch",
        actor_name="Intake", message_type="intake",
        content="ERP alert: Supplier A delayed shipment #4521 by 9 days.", confidence=1.0,
    ))
    db.add(Precedent(
        run_id="RUN-4521", category="Supply Chain",
        situation="Primary supplier delayed >7 days with under 7 days of stock on hand.",
        options_json=["Full expedited Vendor B", "Split expedited + standard PO"],
        decision="Split PO: 200 units expedited via Supplier B + 300 standard cadence.",
        outcome="Avoided stockout at +4.0% cost delta.", cost_delta_pct=4.0,
    ))
    db.add(ShadowDecision(
        agent_id="procurement", incident_id="INC-4521",
        agent_choice="Split PO via Supplier B ($6,400)",
        human_choice="Split PO via Supplier B ($6,400)",
        agreed=True, notes="Matched senior buyer decision.",
    ))
    db.add(AuditLog(
        actor_type="system", actor_id="seed", action="database.seeded",
        resource_type="system", resource_id="nexora",
        detail_json={"note": "Initial Milestone 2 company and roster seed"},
    ))


def seed_all(db: Session) -> dict[str, int]:
    if db.scalar(select(func.count(Agent.id))) == 0:
        _seed_company(db)
        _seed_operations(db)
        db.commit()

    return {
        "agents": db.scalar(select(func.count(Agent.id))) or 0,
        "suppliers": db.scalar(select(func.count(Supplier.id))) or 0,
        "inventory": db.scalar(select(func.count(InventoryItem.id))) or 0,
        "orders": db.scalar(select(func.count(PurchaseOrder.id))) or 0,
        "budgets": db.scalar(select(func.count(Budget.id))) or 0,
        "tickets": db.scalar(select(func.count(Ticket.id))) or 0,
        "employees": db.scalar(select(func.count(Employee.id))) or 0,
        "incidents": db.scalar(select(func.count(Incident.id))) or 0,
        "runs": db.scalar(select(func.count(Run.id))) or 0,
        "policies": db.scalar(select(func.count(Policy.id))) or 0,
        "integrations": db.scalar(select(func.count(Integration.id))) or 0,
    }


if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as session:
        counts = seed_all(session)
    print("Seeded NEXORA OPS row counts:", counts)
