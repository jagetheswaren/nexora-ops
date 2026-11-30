from mcp.server.mcpserver import MCPServer
from sqlalchemy import select

from app.database.connection import SessionLocal
from app.models import InventoryItem, Supplier

mcp = MCPServer("nexora-ops-tools")


@mcp.tool()
def get_inventory(sku: str = "SKU-210") -> dict[str, object]:
    """Read inventory coverage and reorder point for an enterprise SKU."""
    with SessionLocal() as db:
        item = db.scalar(select(InventoryItem).where(InventoryItem.sku == sku))
        if not item:
            return {"found": False, "sku": sku}
        days_of_stock = round(item.on_hand / max(item.avg_daily_demand, 0.1), 2)
        return {
            "found": True,
            "sku": item.sku,
            "name": item.name,
            "on_hand": item.on_hand,
            "reorder_point": item.reorder_point,
            "avg_daily_demand": item.avg_daily_demand,
            "days_of_stock": days_of_stock,
            "supplier_id": item.supplier_id,
        }


@mcp.tool()
def list_suppliers() -> list[dict[str, object]]:
    """List registered enterprise suppliers with lead time and reliability."""
    with SessionLocal() as db:
        rows = db.scalars(select(Supplier).order_by(Supplier.id)).all()
        return [
            {
                "id": s.id,
                "name": s.name,
                "lead_time_mean": s.lead_time_mean,
                "reliability": s.reliability,
                "price_index": s.price_index,
            }
            for s in rows
        ]


if __name__ == "__main__":
    mcp.run(transport="stdio")
