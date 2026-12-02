import logging

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agents.critic import CriticAgent
from app.agents.finance import FinanceAgent
from app.agents.hr_ops import HROpsAgent
from app.agents.orchestrator import OrchestratorAgent
from app.agents.support import SupportAgent
from app.database.connection import SessionLocal
from app.gateway.providers import LLMProvider
from app.models import Budget, Incident, Run, Simulation, Ticket
from app.policy.gate import evaluate_authority_gate
from app.twin.simulator import simulate_ticket_spike
from app.websocket.hub import hub
from app.workflow.common import apply_gate_and_finish, record_step

logger = logging.getLogger("nexora.workflow.ticket_spike")


def execute_ticket_spike_run(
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

        spike_multiplier = float(inc.payload_json.get("spike_multiplier", 3.0))
        record_step(
            db, run_id=run_id, step_index=0, stage_label="Intake",
            from_node="intake", to_node="orchestrator", edge_id="e-intake-orch",
            actor_name="Intake", msg_type="intake",
            content=f"{inc.title}: {inc.summary}", confidence=1.0,
        )

        orch = OrchestratorAgent()
        sup = SupportAgent()
        hr = HROpsAgent()
        fin = FinanceAgent()
        critic = CriticAgent()

        plan, _ = orch.create_plan(
            db, incident_title=inc.title, incident_summary=inc.summary,
            run_id=run_id, category="Support", custom_providers=custom_providers,
        )
        run.playbook_id = plan.playbook_id
        run.current_stage = "triage"
        db.commit()
        record_step(
            db, run_id=run_id, step_index=1, stage_label="Plan",
            from_node="orchestrator", to_node="support", edge_id="e-orch-sup",
            actor_name="Orchestrator", msg_type="plan",
            content=f"Plan ({plan.playbook_id}): {plan.goal}. {plan.reasoning}",
            confidence=plan.confidence,
        )

        triage, _ = sup.triage(
            db, spike_multiplier=spike_multiplier, run_id=run_id, custom_providers=custom_providers
        )
        record_step(
            db, run_id=run_id, step_index=2, stage_label="Support Triage",
            from_node="support", to_node="critic", edge_id="e-sup-critic",
            actor_name="Support", msg_type="proposal",
            content=(
                f"Triaged {triage.open_ticket_count} open ({triage.urgent_ticket_count} urgent). "
                f"Auto-reply {triage.auto_reply_count}, escalate {triage.escalate_count}; "
                f"request {triage.shift_hours_needed}h standby. {triage.reasoning}"
            ),
            confidence=triage.confidence,
        )

        staffing, _ = hr.staffing_plan(
            db,
            shift_hours_needed=triage.shift_hours_needed,
            urgent_tickets=triage.urgent_ticket_count,
            run_id=run_id,
            custom_providers=custom_providers,
        )
        record_step(
            db, run_id=run_id, step_index=3, stage_label="HR / Ops Staffing",
            from_node="orchestrator", to_node="hr-ops", edge_id="e-orch-hr",
            actor_name="HR / Ops", msg_type="proposal",
            content=(
                f"Assigned {staffing.assigned_staff_count} standby agents for "
                f"{staffing.shift_hours}h at ${staffing.overtime_cost_usd:,.0f}. "
                f"{staffing.reasoning}"
            ),
            confidence=staffing.confidence,
        )

        verdict, _ = fin.review(
            db,
            department="Support",
            proposed_cost_usd=staffing.overtime_cost_usd,
            proposal_summary=staffing.reasoning,
            run_id=run_id,
            custom_providers=custom_providers,
        )
        record_step(
            db, run_id=run_id, step_index=4, stage_label="Budget Check",
            from_node="orchestrator", to_node="finance", edge_id="e-orch-fin",
            actor_name="Finance",
            msg_type="objection" if verdict.verdict == "object" else "proposal",
            content=f"Finance verdict: {verdict.verdict}. {verdict.reasoning}",
            confidence=verdict.confidence,
        )

        review, _ = critic.critique(
            db,
            procurement_summary=(
                f"Staffing ${staffing.overtime_cost_usd:,.0f}: {staffing.reasoning}"
            ),
            finance_summary=f"{verdict.verdict}: {verdict.reasoning}",
            run_id=run_id,
            custom_providers=custom_providers,
        )
        record_step(
            db, run_id=run_id, step_index=5, stage_label="Risk Review",
            from_node="hr-ops", to_node="critic", edge_id="e-hr-critic",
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
                f"Support triage: {triage.reasoning}\nHR staffing: {staffing.reasoning}\n"
                f"Finance: {verdict.reasoning}\nCritic: {review.suggested_fix}"
            ),
            run_id=run_id,
            custom_providers=custom_providers,
        )

        open_tickets = (
            db.scalar(select(func.count(Ticket.id)).where(Ticket.status == "open"))
            or max(18, triage.open_ticket_count)
        )
        budget = db.scalar(select(Budget).where(Budget.department == "Support"))
        remaining_budget = (budget.total_usd - budget.spent_usd) if budget else 18000.0
        proposed_cost = min(final_plan.total_cost_usd, staffing.overtime_cost_usd or 480.0)

        twin = simulate_ticket_spike(
            open_tickets=open_tickets,
            spike_multiplier=spike_multiplier,
            staff_assigned=staffing.assigned_staff_count,
            shift_hours=staffing.shift_hours,
            overtime_cost_usd=proposed_cost,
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
        record_step(
            db, run_id=run_id, step_index=6, stage_label="Twin Simulation",
            from_node="critic", to_node="twin", edge_id="e-critic-twin",
            actor_name="Digital Twin", msg_type="simulation",
            content=(
                f"Risk {twin.before_risk} -> {twin.after_risk} "
                f"(SLA breach {twin.stockout_before_pct}% -> {twin.stockout_after_pct}%, "
                f"cost ${twin.cost_usd:,.0f})."
            ),
            confidence=twin.confidence,
        )

        acting_agent = sup.load_profile(db)
        gate_eval = evaluate_authority_gate(
            agent_name=acting_agent.name,
            agent_level=acting_agent.autonomy_level,
            spend_limit_usd=acting_agent.spend_limit_usd,
            risk_limit=acting_agent.risk_limit,
            proposed_cost_usd=proposed_cost,
            after_risk=twin.after_risk,
            remaining_budget_usd=remaining_budget,
            unresolved_objections=final_plan.unresolved_objections,
        )
        run.brief_headline = final_plan.executive_summary
        apply_gate_and_finish(
            db,
            run=run,
            sim_row=sim_row,
            acting_agent=acting_agent,
            gate_eval=gate_eval,
            proposed_cost_usd=proposed_cost,
            category="Support",
            options_json=["Auto-reply FAQ + 2 standby agents", "Escalate L1 queue"],
            gate_step_index=7,
        )
    except Exception as exc:
        logger.exception("Ticket spike workflow %s failed: %s", run_id, exc)
        failed_run = db.get(Run, run_id)
        if failed_run:
            failed_run.status = "failed"
            failed_run.outcome_summary = str(exc)
            db.commit()
        hub.emit_sync(run_id, {"event": "error", "run_id": run_id, "detail": str(exc)})
    finally:
        if owns_session:
            db.close()
