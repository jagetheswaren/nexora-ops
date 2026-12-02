from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select

from app.core.security import require_admin
from app.database.connection import DbSession
from app.models import (
    AuditLog,
    Budget,
    Employee,
    Integration,
    InventoryItem,
    Policy,
    PurchaseOrder,
    Supplier,
    Ticket,
)
from app.schemas.m2 import (
    AuditLogOut,
    CompanySummaryOut,
    IntegrationOut,
    PolicyOut,
    PolicyUpdate,
)

router = APIRouter(prefix="/api/v1", tags=["governance"])


@router.get("/policies", response_model=list[PolicyOut])
def list_policies(db: DbSession) -> list[Policy]:
    return list(db.scalars(select(Policy).order_by(Policy.name)).all())


@router.put(
    "/policies/{policy_id}",
    response_model=PolicyOut,
    dependencies=[Depends(require_admin)],
)
def update_policy(
    policy_id: str,
    body: PolicyUpdate,
    db: DbSession,
) -> Policy:
    policy = db.get(Policy, policy_id)
    if not policy:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Policy not found")
    policy.rule_json = body.rule_json
    policy.is_active = body.is_active
    db.add(
        AuditLog(
            actor_type="user",
            actor_id="api",
            action="policy.updated",
            resource_type="policy",
            resource_id=policy.id,
            detail_json={"rule_json": body.rule_json, "is_active": body.is_active},
        )
    )
    db.commit()
    db.refresh(policy)
    return policy


@router.get("/audit-logs", response_model=list[AuditLogOut])
def list_audit_logs(db: DbSession, limit: int = 100) -> list[AuditLog]:
    safe_limit = max(1, min(limit, 500))
    return list(
        db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(safe_limit)).all()
    )


@router.get("/integrations", response_model=list[IntegrationOut])
def list_integrations(db: DbSession) -> list[Integration]:
    return list(db.scalars(select(Integration).order_by(Integration.provider)).all())


@router.get("/company/summary", response_model=CompanySummaryOut)
def get_company_summary(db: DbSession) -> CompanySummaryOut:
    return CompanySummaryOut(
        suppliers=db.scalar(select(func.count(Supplier.id))) or 0,
        inventory_skus=db.scalar(select(func.count(InventoryItem.id))) or 0,
        low_stock_skus=db.scalar(
            select(func.count(InventoryItem.id)).where(
                InventoryItem.on_hand < InventoryItem.reorder_point
            )
        )
        or 0,
        open_orders=db.scalar(
            select(func.count(PurchaseOrder.id)).where(PurchaseOrder.status != "closed")
        )
        or 0,
        departments=db.scalar(select(func.count(Budget.id))) or 0,
        open_tickets=db.scalar(
            select(func.count(Ticket.id)).where(Ticket.status == "open")
        )
        or 0,
        employees=db.scalar(select(func.count(Employee.id))) or 0,
    )


@router.get("/company/overview")
def get_company_overview(db: DbSession) -> dict[str, object]:
    budgets = list(db.scalars(select(Budget).order_by(Budget.department)).all())
    low_stock = list(
        db.scalars(
            select(InventoryItem)
            .where(InventoryItem.on_hand < InventoryItem.reorder_point)
            .order_by(InventoryItem.on_hand)
            .limit(8)
        ).all()
    )
    suppliers = list(db.scalars(select(Supplier).order_by(Supplier.id)).all())
    orders = list(
        db.scalars(select(PurchaseOrder).order_by(PurchaseOrder.created_at.desc()).limit(6)).all()
    )
    return {
        "budgets": [
            {
                "department": b.department,
                "total_usd": b.total_usd,
                "spent_usd": b.spent_usd,
                "remaining_usd": round(b.total_usd - b.spent_usd, 2),
            }
            for b in budgets
        ],
        "low_stock_items": [
            {
                "sku": item.sku,
                "name": item.name,
                "on_hand": item.on_hand,
                "reorder_point": item.reorder_point,
                "days_of_stock": round(item.on_hand / max(item.avg_daily_demand, 0.1), 1),
            }
            for item in low_stock
        ],
        "suppliers": [
            {
                "id": s.id,
                "name": s.name,
                "lead_time_mean": s.lead_time_mean,
                "reliability": s.reliability,
            }
            for s in suppliers
        ],
        "recent_orders": [
            {
                "id": o.id,
                "sku": o.sku,
                "qty": o.qty,
                "supplier_id": o.supplier_id,
                "status": o.status,
                "cost_usd": o.cost_usd,
            }
            for o in orders
        ],
    }
