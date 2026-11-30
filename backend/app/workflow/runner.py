import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.critic import CriticAgent
from app.agents.finance import FinanceAgent
from app.agents.orchestrator import OrchestratorAgent
from app.agents.procurement import ProcurementAgent
from app.database.connection import SessionLocal
from app.gateway.providers import LLMProvider
from app.models import (
    Agent,
    AuditLog,
    AuthorityDecision,
    Budget,
    Incident,
    InventoryItem,
    Precedent,
    Run,
    RunMessage,
    Simulation,
    Supplier,
)
from app.models.base import utc_now
from app.policy.gate import evaluate_authority_gate
from app.services.trust_service import record_agent_outcome
from app.twin.simulator import simulate_supplier_delay
from app.websocket.hub import hub

logger = logging.getLogger("nexora.workflow")


def _record_step(
    db: Session,
    *,
    run_id: str,
    step_index: int,
    stage_label: str,
    from_node: str,
    to_node: str,
    edge_id: str,
    actor_name: str,
    msg_type: str,
    content: str,
    confidence: float,
) -> RunMessage:
    msg = RunMessage(
        run_id=run_id,
        step_index=step_index,
        stage_label=stage_label,
        from_node_id=from_node,
        to_node_id=to_node,
        edge_id=edge_id,
        actor_name=actor_name,
        message_type=msg_type,
        content=content,
        confidence=confidence,
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    hub.emit_sync(
        run_id,
        {
            "event": "run_message",
            "run_id": run_id,
            "step_index": step_index,
            "stage_label": stage_label,
            "edge_id": edge_id,
            "to_node_id": to_node,
            "actor_name": actor_name,
            "content": content,
            "confidence": confidence,
        },
    )
    return msg


def _finalize_outcome(
    db: Session,
    *,
    run: Run,
    sim: Simulation,
    acting_agent: Agent,
    step_index: int,
    approved: bool,
    human_override: bool,
    decided_by: str,
) -> None:
    if approved:
        actual_risk = round(sim.after_risk, 1)
        sim.actual_risk = actual_risk
        prediction_error = abs(sim.after_risk - actual_risk)
        outcome_ok = True
        run.status = "completed"
        run.current_stage = "executive_brief"
        run.completed_at = utc_now()
        run.outcome_summary = (
            f"Approved by {decided_by}. Actual risk ({actual_risk}) matched "
            f"Twin forecast ({sim.after_risk})."
        )
    else:
        prediction_error = 0.0
        outcome_ok = False
        run.status = "rejected"
        run.current_stage = "outcome_rejected"
        run.completed_at = utc_now()
        run.outcome_summary = f"Rejected by {decided_by}; execution halted."

    result, event = record_agent_outcome(
        db,
        acting_agent,
        prediction_error=prediction_error,
        outcome_ok=outcome_ok,
        human_override=human_override,
        run_id=run.id,
    )
    _record_step(
        db,
        run_id=run.id,
        step_index=step_index,
        stage_label="Outcome & Trust",
        from_node="approval",
        to_node="outcome",
        edge_id="e-app-out",
        actor_name="Trust Engine",
        msg_type="outcome",
        content=f"{result.reason} (Trust: {result.previous_score} -> {result.new_score})",
        confidence=1.0,
    )
    db.add(
        Precedent(
            run_id=run.id,
            category="Supply Chain",
            situation=run.brief_headline,
            options_json=["Backup expedite", "Split expedited + standard PO"],
            decision=run.outcome_summary,
            outcome=f"Trust {result.event_type}: {result.new_level} ({result.new_score}%)",
            cost_delta_pct=sim.cost_delta_pct,
        )
    )
    db.add(
        AuditLog(
            actor_type="human" if decided_by != "authority_gate" else "system",
            actor_id=decided_by,
            action="run.completed" if approved else "run.rejected",
            resource_type="run",
            resource_id=run.id,
            detail_json={"trust_event": event.id, "brief": run.brief_headline},
        )
    )
    db.commit()
    hub.emit_sync(
        run.id,
        {
            "event": "run_finished",
            "run_id": run.id,
            "status": run.status,
            "trust_score": result.new_score,
            "autonomy_level": result.new_level,
        },
    )


def execute_supplier_delay_run(
    run_id: str,
    *,
    db_override: Session | None = None,
    custom_providers: list[LLMProvider] | None = None,
) -> None:
    db = db_override or SessionLocal()
    owns_session = db_override is None
    try:
        run = db.get(Run, run_id)
        if not run:
            return
        inc = db.get(Incident, run.incident_id)
        if not inc:
            return

        run.status = "running"
        run.current_stage = "intake"
        db.commit()
        hub.emit_sync(run_id, {"event": "run_started", "run_id": run_id})

        sku = str(inc.payload_json.get("sku", "SKU-210"))
        delay_days = int(inc.payload_json.get("delay_days", 9))

        _record_step(
            db, run_id=run_id, step_index=0, stage_label="Intake",
            from_node="intake", to_node="orchestrator", edge_id="e-intake-orch",
            actor_name="Intake", msg_type="intake",
            content=f"{inc.title}: {inc.summary}", confidence=1.0,
        )

        orch = OrchestratorAgent()
        proc = ProcurementAgent()
        fin = FinanceAgent()
        critic = CriticAgent()

        plan, _ = orch.create_plan(
            db, incident_title=inc.title, incident_summary=inc.summary,
            run_id=run_id, custom_providers=custom_providers,
        )
        run.playbook_id = plan.playbook_id
        run.current_stage = "plan"
        db.commit()
        _record_step(
            db, run_id=run_id, step_index=1, stage_label="Plan",
            from_node="orchestrator", to_node="procurement", edge_id="e-orch-proc",
            actor_name="Orchestrator", msg_type="plan",
            content=f"Plan ({plan.playbook_id}): {plan.goal}. {plan.reasoning}",
            confidence=plan.confidence,
        )

        proposal, _ = proc.propose(
            db, sku=sku, delay_days=delay_days, run_id=run_id, custom_providers=custom_providers,
        )
        _record_step(
            db, run_id=run_id, step_index=2, stage_label="Specialist Proposal",
            from_node="procurement", to_node="critic", edge_id="e-proc-critic",
            actor_name="Procurement", msg_type="proposal",
            content=(
                f"Propose {proposal.vendor_name} ({proposal.expedite_qty} expedite + "
                f"{proposal.standard_qty} standard) at ${proposal.estimated_cost_usd:,.0f}. "
                f"{proposal.reasoning}"
            ),
            confidence=proposal.confidence,
        )

        verdict, _ = fin.review(
            db,
            department="Operations",
            proposed_cost_usd=proposal.estimated_cost_usd,
            proposal_summary=proposal.reasoning,
            run_id=run_id,
            custom_providers=custom_providers,
        )
        _record_step(
            db, run_id=run_id, step_index=3, stage_label="Debate Round 1",
            from_node="orchestrator", to_node="finance", edge_id="e-orch-fin",
            actor_name="Finance",
            msg_type="objection" if verdict.verdict == "object" else "proposal",
            content=f"Finance verdict: {verdict.verdict}. {verdict.reasoning}",
            confidence=verdict.confidence,
        )

        review, _ = critic.critique(
            db,
            procurement_summary=f"${proposal.estimated_cost_usd:,.0f}: {proposal.reasoning}",
            finance_summary=f"{verdict.verdict}: {verdict.reasoning}",
            run_id=run_id,
            custom_providers=custom_providers,
        )
        _record_step(
            db, run_id=run_id, step_index=4, stage_label="Debate Compromise",
            from_node="finance", to_node="critic", edge_id="e-fin-critic",
            actor_name="Risk / Critic", msg_type="revision",
            content=(
                f"Compromise: {review.suggested_fix} (${review.compromise_cost_usd:,.0f}). "
                f"{review.reasoning}"
            ),
            confidence=review.confidence,
        )

        final_plan, _ = orch.merge_plan(
            db,
            context_summary=(
                f"Procurement: {proposal.reasoning}\nFinance: {verdict.reasoning}\n"
                f"Critic compromise: {review.suggested_fix} (${review.compromise_cost_usd:,.0f})"
            ),
            run_id=run_id,
            custom_providers=custom_providers,
        )

        item = db.scalar(select(InventoryItem).where(InventoryItem.sku == sku))
        sup_primary = db.get(Supplier, "SUP-01")
        sup_backup = db.get(Supplier, "SUP-02")
        budget = db.scalar(select(Budget).where(Budget.department == "Operations"))
        remaining_budget = (budget.total_usd - budget.spent_usd) if budget else 14400.0

        twin = simulate_supplier_delay(
            on_hand=item.on_hand if item else 150,
            avg_daily_demand=item.avg_daily_demand if item else 25.0,
            unit_cost=item.unit_cost if item else 32.0,
            primary_lead_mean=sup_primary.lead_time_mean if sup_primary else 5.0,
            primary_lead_sd=sup_primary.lead_time_sd if sup_primary else 1.8,
            primary_reliability=sup_primary.reliability if sup_primary else 0.84,
            delay_days=float(delay_days),
            backup_lead_mean=sup_backup.lead_time_mean if sup_backup else 6.0,
            backup_lead_sd=sup_backup.lead_time_sd if sup_backup else 0.8,
            backup_reliability=sup_backup.reliability if sup_backup else 0.96,
            expedite_qty=final_plan.expedite_qty,
            proposed_cost_usd=final_plan.total_cost_usd,
            remaining_budget_usd=remaining_budget,
        )
        sim_row = Simulation(
            run_id=run_id,
            before_risk=twin.before_risk,
            after_risk=twin.after_risk,
            cost_usd=twin.cost_usd,
            cost_delta_pct=twin.cost_delta_pct,
            days_of_stock_before=twin.days_of_stock_before,
            days_of_stock_after=twin.days_of_stock_after,
            stockout_before_pct=twin.stockout_before_pct,
            stockout_after_pct=twin.stockout_after_pct,
            confidence=twin.confidence,
        )
        db.add(sim_row)
        db.commit()
        db.refresh(sim_row)
        _record_step(
            db, run_id=run_id, step_index=5, stage_label="Twin Simulation",
            from_node="critic", to_node="twin", edge_id="e-critic-twin",
            actor_name="Digital Twin", msg_type="simulation",
            content=(
                f"Risk {twin.before_risk} -> {twin.after_risk} "
                f"(stockout {twin.stockout_before_pct}% -> {twin.stockout_after_pct}%, "
                f"cost ${twin.cost_usd:,.0f})."
            ),
            confidence=twin.confidence,
        )

        acting_agent = proc.load_profile(db)
        gate_eval = evaluate_authority_gate(
            agent_name=acting_agent.name,
            agent_level=acting_agent.autonomy_level,
            spend_limit_usd=acting_agent.spend_limit_usd,
            risk_limit=acting_agent.risk_limit,
            proposed_cost_usd=final_plan.total_cost_usd,
            after_risk=twin.after_risk,
            remaining_budget_usd=remaining_budget,
            unresolved_objections=final_plan.unresolved_objections,
        )
        gate_row = AuthorityDecision(
            run_id=run_id,
            acting_agent_id=acting_agent.id,
            agent_level=acting_agent.autonomy_level,
            spend_limit_usd=acting_agent.spend_limit_usd,
            proposed_cost_usd=final_plan.total_cost_usd,
            verdict=gate_eval.verdict,
            reason=gate_eval.reason,
        )
        db.add(gate_row)
        run.brief_headline = final_plan.executive_summary
        db.commit()
        _record_step(
            db, run_id=run_id, step_index=6, stage_label="Authority Gate",
            from_node="twin", to_node="gate", edge_id="e-twin-gate",
            actor_name="Authority Gate", msg_type="gate",
            content=f"{gate_eval.verdict}: {gate_eval.reason}",
            confidence=1.0,
        )

        if gate_eval.verdict == "AUTO_EXECUTE":
            _record_step(
                db, run_id=run_id, step_index=7, stage_label="Execute",
                from_node="gate", to_node="approval", edge_id="e-gate-app",
                actor_name="Authority Gate", msg_type="gate",
                content="Auto-executed within spend & risk limits.", confidence=1.0,
            )
            _finalize_outcome(
                db, run=run, sim=sim_row, acting_agent=acting_agent,
                step_index=8, approved=True, human_override=False, decided_by="authority_gate",
            )
        elif gate_eval.verdict == "BLOCKED":
            run.status = "blocked"
            run.current_stage = "authority_gate"
            run.outcome_summary = gate_eval.reason
            db.commit()
            _record_step(
                db, run_id=run_id, step_index=7, stage_label="Blocked",
                from_node="gate", to_node="approval", edge_id="e-gate-app",
                actor_name="Authority Gate", msg_type="gate",
                content=gate_eval.reason, confidence=1.0,
            )
        else:
            run.status = "waiting_approval"
            run.current_stage = "approval"
            run.outcome_summary = gate_eval.reason
            db.commit()
            _record_step(
                db, run_id=run_id, step_index=7, stage_label="Awaiting Approval",
                from_node="gate", to_node="approval", edge_id="e-gate-app",
                actor_name="Approval Queue", msg_type="gate",
                content=f"Escalated for manager confirmation: {gate_eval.reason}",
                confidence=1.0,
            )
            hub.emit_sync(
                run_id,
                {"event": "approval_needed", "run_id": run_id, "reason": gate_eval.reason},
            )
    except Exception as exc:
        logger.exception("Workflow run %s failed: %s", run_id, exc)
        failed_run = db.get(Run, run_id)
        if failed_run:
            failed_run.status = "failed"
            failed_run.outcome_summary = str(exc)
            db.commit()
        hub.emit_sync(run_id, {"event": "error", "run_id": run_id, "detail": str(exc)})
    finally:
        if owns_session:
            db.close()


def decide_waiting_run(
    db: Session,
    *,
    run_id: str,
    approved: bool,
    decided_by: str,
    notes: str = "",
) -> Run:
    run = db.get(Run, run_id)
    if not run:
        raise ValueError("Run not found")
    if run.status != "waiting_approval":
        raise ValueError(f"Run is in state '{run.status}', not 'waiting_approval'")

    gate = db.scalar(select(AuthorityDecision).where(AuthorityDecision.run_id == run_id))
    sim = db.scalar(select(Simulation).where(Simulation.run_id == run_id))
    if not gate or not sim:
        raise ValueError("Missing gate decision or simulation for run")

    agent = db.get(Agent, gate.acting_agent_id)
    if not agent:
        raise ValueError("Acting agent not found")

    gate.decided_by = decided_by
    gate.decided_at = utc_now()
    if notes:
        gate.reason = f"{gate.reason} Note: {notes}"

    _finalize_outcome(
        db,
        run=run,
        sim=sim,
        acting_agent=agent,
        step_index=8,
        approved=approved,
        human_override=not approved,
        decided_by=decided_by,
    )
    return run
