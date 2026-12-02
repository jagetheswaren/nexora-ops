from pydantic import Field
from sqlalchemy.orm import Session

from app.agents.base import AgentOutput, BaseAgent
from app.gateway.providers import LLMProvider
from app.models import LLMCall


class CriticReview(AgentOutput):
    objections: list[str]
    risk_score: float = Field(ge=0.0, le=100.0)
    suggested_fix: str
    compromise_cost_usd: float = Field(ge=0.0)
    compromise_expedite_qty: int = Field(ge=1)
    compromise_standard_qty: int = Field(ge=0)


class CriticAgent(BaseAgent):
    agent_id = "critic"
    system_prompt = (
        "You are the NEXORA OPS Risk / Critic Agent. Challenge proposals against budget "
        "and stockout/SLA risks using input numbers, and propose a concrete compromise."
    )

    def critique(
        self,
        db: Session,
        *,
        procurement_summary: str,
        finance_summary: str,
        run_id: str,
        custom_providers: list[LLMProvider] | None = None,
    ) -> tuple[CriticReview, LLMCall]:
        prompt = (
            f"Procurement proposal: {procurement_summary}\n"
            f"Finance verdict: {finance_summary}\n"
            "Identify objections, risk_score (0-100), and a split-order compromise if needed."
        )
        return self.run_structured(
            db, prompt=prompt, schema=CriticReview, risk_score=50.0,
            complexity="high", run_id=run_id, custom_providers=custom_providers,
        )
