import csv
import hmac
import io

from fastapi import APIRouter, Header, HTTPException, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.core.config import get_settings
from app.database.connection import DbSession
from app.integrations.slack import send_slack_message
from app.models import AuditLog, PurchaseOrder

router = APIRouter(tags=["slice4"])


class SlackNotifyRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    summary: str = Field(min_length=1, max_length=2000)
    run_id: str | None = None


class AdminVerifyRequest(BaseModel):
    password: str = ""


def _check_admin_header(provided: str | None) -> None:
    expected = get_settings().admin_password.strip()
    if not expected:
        return
    if not provided or not hmac.compare_digest(provided, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-Admin-Password header.",
        )


@router.get("/api/v1/integrations/status")
def get_integrations_status() -> dict[str, object]:
    s = get_settings()
    return {
        "slack": {
            "configured": bool(s.slack_webhook_url.strip()),
            "status": "configured" if s.slack_webhook_url.strip() else "not_configured",
        },
        "gemini": {
            "configured": bool(s.gemini_api_key.strip()),
            "status": "configured" if s.gemini_api_key.strip() else "not_configured",
        },
        "ollama": {
            "configured": True,
            "base_url": s.ollama_base_url,
            "status": "local_configured",
        },
        "admin_auth": {
            "configured": bool(s.admin_password.strip()),
            "status": "enforced" if s.admin_password.strip() else "not_configured",
        },
    }


@router.post("/api/v1/integrations/slack/notify")
def notify_slack(
    body: SlackNotifyRequest,
    db: DbSession,
    x_admin_password: str | None = Header(default=None),
) -> dict[str, object]:
    _check_admin_header(x_admin_password)
    result = send_slack_message(
        webhook_url=get_settings().slack_webhook_url,
        title=body.title,
        summary=body.summary,
        run_id=body.run_id,
    )
    db.add(
        AuditLog(
            actor_type="user",
            actor_id="api",
            action=f"slack.{result['status']}",
            resource_type="integration",
            resource_id="slack",
            detail_json={"run_id": body.run_id, "title": body.title},
        )
    )
    db.commit()
    return result


@router.get("/api/v1/orders/export.csv")
def export_purchase_orders_csv(db: DbSession) -> Response:
    orders = list(db.scalars(select(PurchaseOrder).order_by(PurchaseOrder.created_at.desc())).all())
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "sku", "qty", "supplier_id", "status", "eta_days", "cost_usd"])
    for order in orders:
        writer.writerow(
            [
                order.id,
                order.sku,
                order.qty,
                order.supplier_id,
                order.status,
                order.eta_days,
                f"{order.cost_usd:.2f}",
            ]
        )
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="nexora_purchase_orders.csv"'},
    )


@router.post("/api/v1/auth/verify")
def verify_admin_password(body: AdminVerifyRequest) -> dict[str, object]:
    expected = get_settings().admin_password.strip()
    if not expected:
        return {"configured": False, "verified": True, "mode": "open_local"}
    if not hmac.compare_digest(body.password, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin password.",
        )
    return {"configured": True, "verified": True, "mode": "password_enforced"}
