from sqlalchemy.orm import Session

from app.models import (
    Agent,
    AuditLog,
    AuthorityDecision,
    Precedent,
    Run,
    RunMessage,
    Simulation,
)
from app.models.base import utc_now
from app.policy.gate import GateEvaluation
from app.services.trust_service import record_agent_outcome
from app.websocket.hub import hub


def record_step(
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


def finalize_outcome(
    db: Session,
    *,
    run: Run,
    sim: Simulation,
    acting_agent: Agent,
    step_index: int,
    approved: bool,
    human_override: bool,
    decided_by: str,
    category: str = "Supply Chain",
    options_json: list[str] | None = None,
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
    record_step(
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
            category=category,
            situation=run.brief_headline,
            options_json=options_json or ["Mitigation A", "Compromise B"],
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


def apply_gate_and_finish(
    db: Session,
    *,
    run: Run,
    sim_row: Simulation,
    acting_agent: Agent,
    gate_eval: GateEvaluation,
    proposed_cost_usd: float,
    category: str,
    options_json: list[str],
    gate_step_index: int = 6,
) -> None:
    gate_row = AuthorityDecision(
        run_id=run.id,
        acting_agent_id=acting_agent.id,
        agent_level=acting_agent.autonomy_level,
        spend_limit_usd=acting_agent.spend_limit_usd,
        proposed_cost_usd=proposed_cost_usd,
        verdict=gate_eval.verdict,
        reason=gate_eval.reason,
    )
    db.add(gate_row)
    db.commit()
    record_step(
        db,
        run_id=run.id,
        step_index=gate_step_index,
        stage_label="Authority Gate",
        from_node="twin",
        to_node="gate",
        edge_id="e-twin-gate",
        actor_name="Authority Gate",
        msg_type="gate",
        content=f"{gate_eval.verdict}: {gate_eval.reason}",
        confidence=1.0,
    )

    if gate_eval.verdict == "AUTO_EXECUTE":
        record_step(
            db,
            run_id=run.id,
            step_index=gate_step_index + 1,
            stage_label="Execute",
            from_node="gate",
            to_node="approval",
            edge_id="e-gate-app",
            actor_name="Authority Gate",
            msg_type="gate",
            content="Auto-executed within spend & risk limits.",
            confidence=1.0,
        )
        finalize_outcome(
            db,
            run=run,
            sim=sim_row,
            acting_agent=acting_agent,
            step_index=gate_step_index + 2,
            approved=True,
            human_override=False,
            decided_by="authority_gate",
            category=category,
            options_json=options_json,
        )
    elif gate_eval.verdict == "BLOCKED":
        run.status = "blocked"
        run.current_stage = "authority_gate"
        run.outcome_summary = gate_eval.reason
        db.commit()
        record_step(
            db,
            run_id=run.id,
            step_index=gate_step_index + 1,
            stage_label="Blocked",
            from_node="gate",
            to_node="approval",
            edge_id="e-gate-app",
            actor_name="Authority Gate",
            msg_type="gate",
            content=gate_eval.reason,
            confidence=1.0,
        )
    else:
        run.status = "waiting_approval"
        run.current_stage = "approval"
        run.outcome_summary = gate_eval.reason
        db.commit()
        record_step(
            db,
            run_id=run.id,
            step_index=gate_step_index + 1,
            stage_label="Awaiting Approval",
            from_node="gate",
            to_node="approval",
            edge_id="e-gate-app",
            actor_name="Approval Queue",
            msg_type="gate",
            content=f"Escalated for manager confirmation: {gate_eval.reason}",
            confidence=1.0,
        )
        hub.emit_sync(
            run.id,
            {"event": "approval_needed", "run_id": run.id, "reason": gate_eval.reason},
        )
