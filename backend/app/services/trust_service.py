from sqlalchemy.orm import Session

from app.models import Agent, AuditLog, TrustEvent
from app.trust.engine import (
    TrustTransitionResult,
    confirm_promotion,
    evaluate_trust_transition,
)


def _persist_transition(
    db: Session,
    agent: Agent,
    result: TrustTransitionResult,
    *,
    run_id: str | None = None,
    confirmed_by: str | None = None,
) -> TrustEvent:
    agent.autonomy_level = result.new_level
    agent.autonomy_label = result.new_label
    agent.trust_score = result.new_score
    agent.runs_total = result.runs_total
    agent.approved_runs = result.approved_runs

    event = TrustEvent(
        agent_id=agent.id,
        run_id=run_id,
        event_type=result.event_type,
        previous_level=result.previous_level,
        new_level=result.new_level,
        previous_score=result.previous_score,
        new_score=result.new_score,
        reason=result.reason,
        confirmed_by=confirmed_by,
    )
    audit = AuditLog(
        actor_type="human" if confirmed_by else "system",
        actor_id=confirmed_by or "trust_engine",
        action=f"trust.{result.event_type}",
        resource_type="agent",
        resource_id=agent.id,
        detail_json={
            "previous_level": result.previous_level,
            "new_level": result.new_level,
            "previous_score": result.previous_score,
            "new_score": result.new_score,
            "promotion_proposed": result.promotion_proposed,
            "reason": result.reason,
        },
    )
    db.add(event)
    db.add(audit)
    db.commit()
    db.refresh(agent)
    db.refresh(event)
    return event


def record_agent_outcome(
    db: Session,
    agent: Agent,
    *,
    prediction_error: float,
    outcome_ok: bool,
    human_override: bool,
    run_id: str | None = None,
) -> tuple[TrustTransitionResult, TrustEvent]:
    result = evaluate_trust_transition(
        current_level=agent.autonomy_level,
        current_score=agent.trust_score,
        runs_total=agent.runs_total,
        approved_runs=agent.approved_runs,
        prediction_error=prediction_error,
        outcome_ok=outcome_ok,
        human_override=human_override,
    )
    event = _persist_transition(db, agent, result, run_id=run_id)
    return result, event


def promote_agent_with_confirmation(
    db: Session,
    agent: Agent,
    *,
    confirmed_by: str,
) -> tuple[TrustTransitionResult, TrustEvent]:
    result = confirm_promotion(
        current_level=agent.autonomy_level,
        current_score=agent.trust_score,
        runs_total=agent.runs_total,
        approved_runs=agent.approved_runs,
    )
    event = _persist_transition(db, agent, result, confirmed_by=confirmed_by)
    return result, event
