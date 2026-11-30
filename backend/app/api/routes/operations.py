from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.database.connection import DbSession
from app.models import AuditLog, AuthorityDecision, Incident, Run, RunMessage, Simulation
from app.schemas.m2 import (
    AuthorityDecisionOut,
    IncidentCreate,
    IncidentOut,
    RunDetailOut,
    RunMessageOut,
    RunSummaryOut,
    SimulationOut,
)

router = APIRouter(prefix="/api/v1", tags=["operations"])


@router.get("/incidents", response_model=list[IncidentOut])
def list_incidents(db: DbSession) -> list[Incident]:
    return list(db.scalars(select(Incident).order_by(Incident.created_at.desc())).all())


@router.post("/incidents", response_model=IncidentOut, status_code=status.HTTP_201_CREATED)
def create_incident(body: IncidentCreate, db: DbSession) -> Incident:
    incident = Incident(
        title=body.title,
        category=body.category,
        source=body.source,
        summary=body.summary,
        payload_json=body.payload_json,
    )
    db.add(incident)
    db.flush()
    db.add(
        AuditLog(
            actor_type="user",
            actor_id="api",
            action="incident.created",
            resource_type="incident",
            resource_id=incident.id,
            detail_json={"title": incident.title, "category": incident.category},
        )
    )
    db.commit()
    db.refresh(incident)
    return incident


@router.get("/runs", response_model=list[RunSummaryOut])
def list_runs(db: DbSession) -> list[Run]:
    return list(db.scalars(select(Run).order_by(Run.created_at.desc())).all())


@router.get("/runs/{run_id}", response_model=RunDetailOut)
def get_run(run_id: str, db: DbSession) -> RunDetailOut:
    run = db.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")

    messages = list(
        db.scalars(
            select(RunMessage).where(RunMessage.run_id == run_id).order_by(RunMessage.step_index)
        ).all()
    )
    sim = db.scalar(select(Simulation).where(Simulation.run_id == run_id))
    gate = db.scalar(select(AuthorityDecision).where(AuthorityDecision.run_id == run_id))

    return RunDetailOut(
        **RunSummaryOut.model_validate(run).model_dump(),
        messages=[RunMessageOut.model_validate(m) for m in messages],
        simulation=SimulationOut.model_validate(sim) if sim else None,
        authority=AuthorityDecisionOut.model_validate(gate) if gate else None,
    )


@router.get("/runs/{run_id}/messages", response_model=list[RunMessageOut])
def list_run_messages(run_id: str, db: DbSession) -> list[RunMessage]:
    run = db.get(Run, run_id)
    if not run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
    return list(
        db.scalars(
            select(RunMessage).where(RunMessage.run_id == run_id).order_by(RunMessage.step_index)
        ).all()
    )
