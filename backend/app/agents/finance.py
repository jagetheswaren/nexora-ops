from typing import Literal

from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.base import AgentOutput, BaseAgent
from app.gateway.providers import LLMProvider
from app.models import Budget, LLMCall


class FinanceVerdict(AgentOutput):
    verdict: Literal["approve", "object"]
    department: str
    remaining_budget_usd: float = Field(ge=0.0)
    proposed_cost_usd: float = Field(ge=0.0)
    max_recommended_usd: float = Field(ge=0.0)


class FinanceAgent(BaseAgent):
    agent_id = "finance"
    system_prompt = (
        "You are the NEXORA OPS Finance Agent. Audit proposed spend against remaining "
        "departmental budget and agent spend caps. Cite exact dollar budget figures from input."
    )

    def review(
        self,
        db: Session,
        *,
        department: str,
        proposed_cost_usd: float,
        proposal_summary: str,
        run_id: str,
        custom_providers: list[LLMProvider] | None = None,
    ) -> tuple[FinanceVerdict, LLMCall]:
        budget = db.scalar(select(Budget).where(Budget.department == department))
        remaining = (budget.total_usd - budget.spent_usd) if budget else 10000.0
        prompt = (
            f"Department: {department}\nRemaining budget: ${remaining:,.2f}\n"
            f"Proposed cost: ${proposed_cost_usd:,.2f}\nProposal: {proposal_summary}\n"
            "Decide verdict ('approve' or 'object') and max_recommended_usd."
        )
        return self.run_structured(
            db, prompt=prompt, schema=FinanceVerdict, risk_score=45.0,
            complexity="high", run_id=run_id, custom_providers=custom_providers,
        )
