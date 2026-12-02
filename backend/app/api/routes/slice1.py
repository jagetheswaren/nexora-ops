from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from pydantic import BaseModel, Field

from app.core.security import require_admin
from app.database.connection import DbSession
from app.models import Incident, Run
from app.websocket.hub import hub
from app.workflow.runner import decide_waiting_run, execute_supplier_delay_run

router = APIRouter(tags=["slice1"])


class StartSupplierDelayRequest(BaseModel):
    sku: str = "SKU-210"
    delay_days: int = Field(default=9, ge=1, le=60)
    title: str = "Supplier A delay 9d"
    summary: str = "SKU-210 has 6 days of stock; primary shipment #4521 delayed 9 days."


class StartRunResponse(BaseModel):
    run_id: str
    incident_id: str
    status: str


class RunDecisionRequest(BaseModel):
    decided_by: str = Field(min_length=2, max_length=120)
    notes: str = ""


@router.post(
    "/api/v1/scenarios/supplier-delay/start",
    response_model=StartRunResponse,
    dependencies=[Depends(require_admin)],
)
def start_supplier_delay(
    body: StartSupplierDelayRequest,
    background_tasks: BackgroundTasks,
    db: DbSession,
) -> StartRunResponse:
    inc = Incident(
        title=body.title,
        category="Supply Chain",
        source="ERP Inventory Webhook",
        summary=body.summary,
        payload_json={"sku": body.sku, "delay_days": body.delay_days},
        status="open",
    )
    db.add(inc)
    db.flush()

    run = Run(
        incident_id=inc.id,
        status="queued",
        current_stage="intake",
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    background_tasks.add_task(execute_supplier_delay_run, run.id)
    return StartRunResponse(run_id=run.id, incident_id=inc.id, status=run.status)


@router.post("/api/v1/runs/{run_id}/approve", dependencies=[Depends(require_admin)])
def approve_run(run_id: str, body: RunDecisionRequest, db: DbSession) -> dict[str, str]:
    try:
        run = decide_waiting_run(
            db, run_id=run_id, approved=True, decided_by=body.decided_by, notes=body.notes
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return {"run_id": run.id, "status": run.status, "outcome_summary": run.outcome_summary}


@router.post("/api/v1/runs/{run_id}/reject", dependencies=[Depends(require_admin)])
def reject_run(run_id: str, body: RunDecisionRequest, db: DbSession) -> dict[str, str]:
    try:
        run = decide_waiting_run(
            db, run_id=run_id, approved=False, decided_by=body.decided_by, notes=body.notes
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return {"run_id": run.id, "status": run.status, "outcome_summary": run.outcome_summary}


@router.websocket("/ws/live")
async def websocket_live(ws: WebSocket) -> None:
    await hub.connect_live(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        hub.disconnect_live(ws)


@router.websocket("/ws/runs/{run_id}")
async def websocket_run(run_id: str, ws: WebSocket) -> None:
    await hub.connect_run(run_id, ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        hub.disconnect_run(run_id, ws)
