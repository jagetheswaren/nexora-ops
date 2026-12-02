from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select

from app.core.security import require_admin
from app.database.connection import DbSession
from app.models import Agent, TrustEvent
from app.schemas.m2 import (
    AgentOut,
    PromoteAgentRequest,
    TrustEvaluateRequest,
    TrustEvaluationResponse,
    TrustEventOut,
)
from app.services.trust_service import (
    promote_agent_with_confirmation,
    record_agent_outcome,
)

router = APIRouter(prefix="/api/v1", tags=["agents"])


@router.get("/agents", response_model=list[AgentOut])
def list_agents(db: DbSession) -> list[Agent]:
    return list(db.scalars(select(Agent).order_by(Agent.id)).all())


@router.get("/agents/{agent_id}", response_model=AgentOut)
def get_agent(agent_id: str, db: DbSession) -> Agent:
    agent = db.get(Agent, agent_id)
    if not agent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    return agent


@router.post(
    "/agents/{agent_id}/trust-evaluate",
    response_model=TrustEvaluationResponse,
    dependencies=[Depends(require_admin)],
)
def evaluate_agent_trust(
    agent_id: str,
    body: TrustEvaluateRequest,
    db: DbSession,
) -> TrustEvaluationResponse:
    agent = db.get(Agent, agent_id)
    if not agent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")

    result, event = record_agent_outcome(
        db,
        agent,
        prediction_error=body.prediction_error,
        outcome_ok=body.outcome_ok,
        human_override=body.human_override,
        run_id=body.run_id,
    )
    return TrustEvaluationResponse(
        agent=AgentOut.model_validate(agent),
        event=TrustEventOut.model_validate(event),
        promotion_proposed=result.promotion_proposed,
    )


@router.post(
    "/agents/{agent_id}/promote",
    response_model=TrustEvaluationResponse,
    dependencies=[Depends(require_admin)],
)
def promote_agent(
    agent_id: str,
    body: PromoteAgentRequest,
    db: DbSession,
) -> TrustEvaluationResponse:
    agent = db.get(Agent, agent_id)
    if not agent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")

    result, event = promote_agent_with_confirmation(
        db,
        agent,
        confirmed_by=body.confirmed_by,
    )
    return TrustEvaluationResponse(
        agent=AgentOut.model_validate(agent),
        event=TrustEventOut.model_validate(event),
        promotion_proposed=result.promotion_proposed,
    )


@router.get("/trust-events", response_model=list[TrustEventOut])
def list_trust_events(db: DbSession) -> list[TrustEvent]:
    return list(db.scalars(select(TrustEvent).order_by(TrustEvent.created_at.desc())).all())
