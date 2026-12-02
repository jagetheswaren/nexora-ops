from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.base import AgentOutput, BaseAgent, find_precedents
from app.gateway.providers import LLMProvider
from app.models import InventoryItem, LLMCall, Supplier


class ProcurementProposal(AgentOutput):
    vendor_id: str
    vendor_name: str
    expedite_qty: int = Field(ge=1)
    standard_qty: int = Field(ge=0)
    estimated_cost_usd: float = Field(ge=0.0)
    lead_time_days: float = Field(gt=0.0)
    cited_precedent_id: str | None = None


class ProcurementAgent(BaseAgent):
    agent_id = "procurement"
    system_prompt = (
        "You are the NEXORA OPS Procurement Agent. Inspect inventory coverage, compare "
        "registered suppliers, cite relevant past precedents, and propose a PO plan. "
        "Always quote exact stock, daily demand, lead time, and cost numbers from input."
    )

    def propose(
        self,
        db: Session,
        *,
        sku: str,
        delay_days: int,
        run_id: str,
        revision_note: str = "",
        custom_providers: list[LLMProvider] | None = None,
    ) -> tuple[ProcurementProposal, LLMCall]:
        item = db.scalar(select(InventoryItem).where(InventoryItem.sku == sku))
        suppliers = list(db.scalars(select(Supplier).order_by(Supplier.id)).all())
        precedents = find_precedents(db, category="Supply Chain", limit=2)

        sup_lines = "\n".join(
            f"- {s.id} ({s.name}): lead={s.lead_time_mean}d, "
            f"rel={s.reliability}, price_idx={s.price_index}"
            for s in suppliers[:4]
        )
        prec_lines = "\n".join(
            f"- {p.id}: {p.situation} -> {p.decision} ({p.outcome})"
            for p in precedents
        )
        inv_text = (
            f"{item.sku} on_hand={item.on_hand}, daily_demand={item.avg_daily_demand}, "
            f"unit_cost=${item.unit_cost}"
            if item
            else f"{sku} (not found)"
        )
        prompt = (
            f"Inventory: {inv_text}\nPrimary supplier delay: {delay_days} days.\n"
            f"Suppliers:\n{sup_lines}\nPrecedents:\n{prec_lines}\n"
            f"{revision_note}\nPropose vendor, expedite_qty, standard_qty, and estimated_cost_usd."
        )
        return self.run_structured(
            db, prompt=prompt, schema=ProcurementProposal, risk_score=40.0,
            complexity="high", run_id=run_id, custom_providers=custom_providers,
        )
