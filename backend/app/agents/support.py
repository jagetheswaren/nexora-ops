from pydantic import Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agents.base import AgentOutput, BaseAgent, find_precedents
from app.gateway.providers import LLMProvider
from app.models import LLMCall, Ticket


class SupportTriagePlan(AgentOutput):
    open_ticket_count: int = Field(ge=0)
    urgent_ticket_count: int = Field(ge=0)
    auto_reply_count: int = Field(ge=0)
    escalate_count: int = Field(ge=0)
    shift_hours_needed: float = Field(ge=1.0, le=72.0)
    estimated_cost_usd: float = Field(ge=0.0)
    cited_precedent_id: str | None = None


class SupportAgent(BaseAgent):
    agent_id = "support"
    system_prompt = (
        "You are the NEXORA OPS Customer Support Agent. Classify ticket spike volume, "
        "quantify SLA risk, and cite exact ticket counts, SLA hours, and precedents."
    )

    def triage(
        self,
        db: Session,
        *,
        spike_multiplier: float,
        run_id: str,
        custom_providers: list[LLMProvider] | None = None,
    ) -> tuple[SupportTriagePlan, LLMCall]:
        open_count = db.scalar(
            select(func.count(Ticket.id)).where(Ticket.status == "open")
        ) or 0
        urgent_count = db.scalar(
            select(func.count(Ticket.id)).where(
                Ticket.status == "open", Ticket.priority.in_(["urgent", "high"])
            )
        ) or 0
        sample_tickets = list(
            db.scalars(select(Ticket).where(Ticket.status == "open").limit(3)).all()
        )
        precedents = find_precedents(db, category="Support", limit=2)

        sample_text = "\n".join(
            f"- {t.id} [{t.priority}, SLA {t.sla_hours}h]: {t.subject}" for t in sample_tickets
        ) or "None"
        prec_text = "\n".join(
            f"- {p.id}: {p.situation} -> {p.decision} ({p.outcome})" for p in precedents
        ) or "None"

        prompt = (
            f"Ticket spike multiplier={spike_multiplier}x, open_tickets={open_count}, "
            f"urgent_or_high={urgent_count}.\nSample tickets:\n{sample_text}\n"
            f"Precedents:\n{prec_text}\n"
            "Return SupportTriagePlan JSON citing exact numbers from input."
        )
        return self.run_structured(
            db, prompt=prompt, schema=SupportTriagePlan, risk_score=30.0,
            complexity="low", run_id=run_id, custom_providers=custom_providers,
        )
